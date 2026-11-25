; msx/cagevdp.asm (included by msx/far21.asm, run from FAR21 at A000h; M6a2, 2026-11-22): the lifts' cage of maps 6-7
; (look 1) drawn into the play field by the VDP, as map 4's platform (msx/liftvdp.asm, option A) and with its job.
; The arcade (V, REA lift_draw $1955A; tools/msxcage.py): a 32 x 80 frame (roof, two bars, floor, 2-px sides; 1,652 of
; its 2,560 pixels pen 0), its column 0 at the lift's x - 15, its row 0 at y - 79; drawn behind RoboCop (his sprites
; stand in front of it on the MSX). Up to two cages are in view (one shaft's lifts lie 128 px apart; the shafts 448).
; Two blocks: the one in LVD (msx/ram.inc: the box drawn, the job's union and box, the picture's lines) and CG2 (lift
; slot 6: the box drawn, the picture's line, the cache's origin, the block's lift and cache; msx/ram.inc). Each tick
; with no VDP job (lv_tick's place, before the drum's): each block keeps its lift while that cage is in view or still
; drawn, a free block takes a cage come into view; then the other block is swapped into LVD and its job's box (cg_want:
; the picture's rows cut to the view's lines, its columns to those the page holds) is set against its box drawn; when
; they differ its job starts, else the first block's is tried (so two moving cages take turns). The job is the lift's
; (ed_job 72-78, df_step -> msx/liftvdp.asm lv_step -> x_cg_step here), on page 2 (msx/equ.inc CG_*: the tile cache's
; rows 9-15 x 0-143, held from the map's start): 72 the page shown under the union into the scratch (only the union's
; lines outside the box drawn when that has the union's columns: 73 covers it); 73 the box drawn's background from
; its block's cache; 74 the job's box's background into the cache; 75 the picture (LMMM TIMP by rectangles); 76 onto the V9938's
; page being built (bp_skip); 77 onto the page shown; 78 drawn. Unlike the platform a box may cross the ring's line
; 255 (vm_copy splits the page's copies at the vertical maps' seam; the scratch and caches never wrap). The other
; VDP objects meet only the block in LVD (the fixed code's df_meet; far10's smt0u): the other block is static then.
; The boss point (M6c): CG2+13 set stops the drawer; a cage drawn stays in the page (on the V9958 the arena plane
; keeps it), and page 2's lines 656-767 are free for the robots (docs: build/archive/m2/f11/m6a2.md).
CG_OFF:    equ CG2+13
CG_Y:      equ CG2+5           ; (word) the y cg_want draws at (CG2+5-+8: step 75's while a job runs)
; (M6a3) The drawer's statistics and per-tick moves, 20 bytes in the tile cache's slot table's tail (tc_slot + 492-511:
; maps 6-7 draw from far fewer tiles; in the dumps' RAM). The lead (cg_pred): a moving cage is drawn where its lift
; will be in the middle of the time its picture shows: from the job's end (S ticks after its start) to the next job's
; end (I ticks later), so lead = v (S + I/2), v the lift's move this tick, S and I running means (x 4) of the moving
; cages' jobs; at most 32 px, within its stops. M6a2's lead (1.5 x the move since the block's last try, stored at every
; try, refused or not) fell to 3 px after a refused tick: the Expert's cage lagged 6.2 lines on average (-27..+8)
CG_ST:     equ tc_slot+492
CG_T:      equ CG_ST           ; the ticks (x_cg_tick's count, every tick)
CG_JT:     equ CG_ST+1         ; the tick the job started
CG_JL:     equ CG_ST+2         ; the tick the last moving cage's job started
CG_MS:     equ CG_ST+3         ; 4 x the moving cages' jobs' mean span (start to drawn, ticks)
CG_MI:     equ CG_ST+4         ; 4 x the mean time between their starts
CG_WHY:    equ CG_ST+5         ; the last refusal: 1 the camera's rows (vr_need2), 2 the scroll's work (bksc_h)
CG_NV:     equ CG_ST+6         ; counts for the lab's log: refusals by the camera's rows, by the scroll's work, ticks
CG_NB:     equ CG_ST+7         ;   a VDP job ran (none tried), cage jobs started
CG_NE:     equ CG_ST+8
CG_NJ:     equ CG_ST+9
CG_K:      equ CG_ST+10        ; the block's lift (cg_try)
CG_VJ:     equ CG_ST+11        ; its move this tick (the job's: moving or static)
CG_RING:   equ CG_ST+12        ; 1: cg_want cuts to the rows the ring holds (cg_try), 0: to the view (cg_view)
CG_V:      equ CG_ST+13        ; 7 bytes: each lift's move this tick (signed px; 0 past 8: a teleport)

x_cg_load:                      ; (lv_load: the map's start, the screen off, the VDP idle) the picture at x 0-31 of
        ld hl,cg_pic            ; page 2's lines CG_PY on, the slots held, the blocks free
        ld de,CG_PY*128-(CG_PY/128)*16384
        ld b,CG_ROWS
cgl1:
        push bc
        ex de,hl
        ld a,CG_PY/128
        call vram_ati
        ex de,hl
        ld bc,16*256+VDP_DATA
        otir
        push hl
        ld hl,128
        add hl,de
        ex de,hl
        pop hl
        pop bc
        djnz cgl1
        ld hl,tc_ref+144        ; the tile cache's rows 9-15, columns 0-8: held (tc_ref 2, the clock passes them)
        ld c,7
cgl2:
        ld b,9
cgl3:
        ld (hl),2
        inc hl
        djnz cgl3
        ld de,7
        add hl,de
        dec c
        jr nz,cgl2
        ld hl,CG2
        ld b,14
        xor a
cgl4:
        ld (hl),a
        inc hl
        djnz cgl4
        ld a,0Fh                ; (no lift; LVD's cache CG_CX0, CG2's CG_CX1)
        ld (LVD+12),a
        or 80h
        ld (CG2+12),a
        ld hl,CG_ST             ; (M6a3) the statistics: S 2 ticks, I 4 to begin with
        ld b,20
cgl5:
        ld (hl),0
        inc hl
        djnz cgl5
        ld a,8
        ld (CG_MS),a
        ld a,16
        ld (CG_MI),a
        ret

x_cg_tick:
        ld a,(CG_OFF)
        or a
        ret nz
        push iy
        call cg_vel             ; (M6a3) every tick: the lifts' moves
        ld a,(ed_job)
        or a
        jr z,cgt1
        ld hl,CG_NE
        inc (hl)
        jr cgt9
cgt1:
        call cg_assign
        call cg_ride            ; (M6a3) the ridden lift's block first (NZ: it is CG2's), else the blocks take turns
        call nz,cg_swap
        call cg_try
        jr nz,cgt9
        call cg_swap
        call cg_try
cgt9:
        pop iy
        ret

cg_ride:                        ; NZ when RoboCop rides the lift of the block in CG2
        ld a,(r_f236)
        and 10h
        ret z
        ld a,(lf_slot)
        ld c,a
        ld a,(CG2+12)
        and 0Fh
        cp c
        jr z,cgrd1
        xor a
        ret
cgrd1:
        or 1
        ret

cg_vel:                         ; CG_T + 1; each lift's move since the last tick into CG_V + k (its y into +12)
        ld hl,CG_T
        inc (hl)
        ld a,(lf_n)
        or a
        ret z
        ld b,a
        ld iy,LF_RAM
        ld hl,CG_V
cgv1:
        push hl
        ld l,(iy+4)
        ld h,(iy+5)
        ld e,(iy+12)
        ld d,(iy+13)
        ld (iy+12),l
        ld (iy+13),h
        or a
        sbc hl,de
        ld de,8
        add hl,de
        ld a,h
        or a
        jr nz,cgv0
        ld a,l
        cp 17
        jr nc,cgv0
        sub 8
        jr cgv2
cgv0:
        xor a
cgv2:
        pop hl
        ld (hl),a
        inc hl
        ld de,14                ; (LF_LEN, msx/lift_far.asm)
        add iy,de
        djnz cgv1
        ret

cg_ema:                         ; HL -> a mean x 4, A = a sample: M - M/4 + A
        ld c,a
        ld a,(hl)
        srl a
        srl a
        neg
        add a,(hl)
        add a,c
        ld (hl),a
        ret

cg_swap:                        ; LVD's +0-+4, +10-+12 and CG2's exchanged
        ld hl,LVD
        ld de,CG2
        ld b,5
        call cgs1
        ld hl,LVD+10
        ld de,CG2+10
        ld b,3
cgs1:
        ld c,(hl)
        ld a,(de)
        ld (hl),a
        ld a,c
        ld (de),a
        inc hl
        inc de
        djnz cgs1
        ret

cg_lift:                        ; A = a lift's slot (0-8): IY -> it
        ld c,a
        add a,a                 ; (LF_LEN 14)
        add a,a
        add a,a
        sub c
        add a,a
        ld c,a
        ld b,0
        ld iy,LF_RAM
        add iy,bc
        ret

cg_view:                        ; A = a lift's slot: NZ when its cage lies in view (cg_want's box not none; LVD+13
        call cg_lift            ; on spent: no job runs)
        xor a
        ld (CG_RING),a
        ld l,(iy+4)
        ld h,(iy+5)
        ld (CG_Y),hl
        call cg_want
        ld a,(LVD+16)
        or a
        ret

cg_assign:                      ; a block whose lift's cage is out of view and not drawn is free; each cage in view
        ld hl,LVD+12            ; with no block takes a free one
        ld de,LVD+3
        call cga_free
        ld hl,CG2+12
        ld de,CG2+3
        call cga_free
        ld a,(lf_n)
        ld b,a
        xor a
cga1:
        push bc
        push af
        ld c,a
        ld a,(LVD+12)
        and 0Fh
        cp c
        jr z,cga3
        ld a,(CG2+12)
        and 0Fh
        cp c
        jr z,cga3
        ld a,c
        call cg_view
        jr z,cga3
        pop af
        push af
        ld hl,LVD+12
        call cga_take
        jr z,cga3
        pop af
        push af
        ld hl,CG2+12
        call cga_take
cga3:
        pop af
        pop bc
        inc a
        djnz cga1
        ret
cga_take:                       ; HL -> a block's lift byte, A = a lift: Z when the block was free and took it
        ld c,a
        ld a,(hl)
        and 0Fh
        cp 0Fh
        ret nz
        ld a,(hl)
        and 80h
        or c
        ld (hl),a
        xor a
        ret
cga_free:                       ; HL -> a block's lift byte, DE -> its box drawn's width
        ld a,(de)
        or a
        ret nz                  ; (drawn: kept till its job takes it off)
        ld a,(hl)
        and 0Fh
        cp 0Fh
        ret z
        push hl
        call cg_view
        pop hl
        ret nz
        ld a,(hl)
        or 0Fh
        ld (hl),a
        ret

cg_try:                         ; the block in LVD: NZ when its job started (or the scroll's work goes first)
        ld a,(LVD+12)
        and 0Fh
        cp 0Fh
        jr z,cgr_none
        ld (CG_K),a
        call cg_lift
        ld a,1                  ; (M6a3: a box to the ring's rows)
        ld (CG_RING),a
        call cg_pred
        call cg_want
        ld a,(LVD+16)
        or a
        call nz,cv_obst
        jr cgr1
cgr_none:
        xor a
        ld (LVD+16),a
cgr1:
        ld a,(LVD+3)            ; the job's box against the one drawn (width 0: none)
        or a
        jr nz,cgr2
        ld a,(LVD+16)
        or a
        ret z                   ; (none drawn, none wanted)
        jr cg_job
cgr2:
        ld a,(LVD+16)
        or a
        jr z,cg_job             ; (drawn, none wanted: its end)
        ld hl,LVD
        ld de,LVD+13
        ld b,5                  ; x (word), line, width, lines
cgr3:
        ld a,(de)
        cp (hl)
        jr nz,cg_job
        inc hl
        inc de
        djnz cgr3
        ld a,(LVD+18)           ; and the picture's line
        ld hl,LVD+10
        cp (hl)
        ret z
cg_job:
        ld a,FAR2_BANK          ; (the camera's rows first: msx/vscroll_far.asm x_vr_need)
        ld hl,vr_need2
        call fx_far
        ld b,1
        ld hl,CG_NV
        jr nz,cg_refuse
        call cv_union           ; NZ: over the scratch: the picture drawn off first
        jr z,cgj1
        xor a
        ld (LVD+16),a
        call cv_union
cgj1:
        ld a,FAR5_BANK          ; (the scroll's work first, as the platform's: msx/liftvdp.asm lv_job)
        ld hl,bksc_h5
        call fx_far
        ld b,2
        ld hl,CG_NB
        jr z,cgj2
cg_refuse:                      ; (M6a3) B = why, HL -> its count: NZ
        ld a,b
        ld (CG_WHY),a
        inc (hl)
        or 1
        ret
cgj2:
        ld hl,CG_NJ             ; (M6a3) the job's start: a moving cage's period's sample
        inc (hl)
        ld a,(CG_T)
        ld (CG_JT),a
        ld a,(CG_VJ)
        or a
        jr z,cgj3
        ld hl,CG_JL
        ld a,(CG_T)
        ld c,(hl)
        ld (hl),a
        sub c
        cp 13
        jr c,cgj4
        ld a,12
cgj4:
        ld hl,CG_MI
        call cg_ema
cgj3:
        xor a
        ld (gn_part),a
        ld (vm_vp),a
        inc a
        ld (LV_ANY),a
        ld a,LV_JOB
        ld (ed_job),a
        or a
        ret

cg_pred:                        ; (M6a3) IY -> the block's lift (CG_K): CG_Y = its y + v (S + I/2) (the lead: CG_ST's
        ld a,(CG_K)             ; comment), within its stops
        ld e,a
        ld d,0
        ld hl,CG_V
        add hl,de
        ld a,(hl)
        ld (CG_VJ),a
        ld hl,0
        or a
        jr z,cgp_0
        ld b,a                  ; B = v
        jp p,cgp_p
        neg
cgp_p:
        ld c,a                  ; C = |v|
        ld a,(CG_MS)
        add a,a
        ld hl,CG_MI
        add a,(hl)
        ld e,a
        ld d,0                  ; DE = 4 (2S + I)
        ld hl,0
cgp_m:
        add hl,de
        dec c
        jr nz,cgp_m
        srl h                   ; / 8: |v| (S + I/2)
        rr l
        srl h
        rr l
        srl h
        rr l
        ld a,h
        or a
        jr nz,cgp_cap
        ld a,l
        cp 33
        jr c,cgp_c
cgp_cap:
        ld l,32
cgp_c:
        ld h,0
        bit 7,b
        jr z,cgp_0
        xor a
        sub l
        ld l,a
        sbc a,a
        ld h,a
cgp_0:
        ld e,(iy+4)
        ld d,(iy+5)
        add hl,de               ; HL = the y it will have
        ld e,(iy+8)             ; not above its top
        ld d,(iy+9)
        or a
        sbc hl,de
        add hl,de
        jr nc,cgp1
        ex de,hl
cgp1:
        ld e,(iy+6)             ; nor below its bottom
        ld d,(iy+7)
        ex de,hl
        or a
        sbc hl,de
        add hl,de
        jr c,cgp2
        ex de,hl
cgp2:
        ld (CG_Y),hl
        ret

cg_want:                        ; IY -> the block's lift, CG_Y its y: the job's box (LVD+13 on), width 0 when none
        xor a
        ld (LVD+16),a
        ld hl,(CG_Y)            ; the picture's row 0: y - CG_DY (its page line the low byte)
        ld de,-CG_DY
        add hl,de
        ld a,l
        ld (LVD+18),a
        push hl
        call cg_bounds          ; (M6a3) DE = the first line a box may take, BC = past its last
        pop hl                  ; HL = its first row (row 0 has pixels)
        or a
        sbc hl,de
        add hl,de
        jr nc,cgw1
        ld h,d
        ld l,e
cgw1:
        push hl                 ; (SP) = its first line
        ld d,b
        ld e,c                  ; DE = past the last line it may take
        ld hl,(CG_Y)
        inc hl                  ; HL = past its last row (y + 1)
        or a
        sbc hl,de
        add hl,de
        jr c,cgw2
        ex de,hl
cgw2:
        pop de                  ; DE = its first line, HL = past its last
        or a
        sbc hl,de
        ret c
        ret z
        ld a,h
        or a
        ret nz
        ld a,l
        ld (LVD+17),a
        ld a,e                  ; (across the ring's line 255 too: vm_copy splits)
        ld (LVD+15),a
        ld l,(iy+2)             ; its columns: from the picture's map x (x - 15 - 256), even sides
        ld h,(iy+3)
        ld de,-271
        add hl,de
        ld (LVD+19),hl
        push hl
        ld de,33
        add hl,de
        res 0,l
        ex (sp),hl              ; (SP) = past its right, even
        res 0,l
        push hl                 ; (SP) = its left, even
        call cv_page            ; DE = the first map x the page holds for it, BC = past the last
        pop hl
        or a
        sbc hl,de
        add hl,de
        jr nc,cgw3
        ex de,hl
cgw3:
        ex (sp),hl              ; (SP) = the left, HL = past the right
        or a
        sbc hl,bc
        add hl,bc
        jr c,cgw4
        ld h,b
        ld l,c
cgw4:
        pop de
        or a
        sbc hl,de
        ret c
        ret z
        ld a,h
        or a
        ret nz
        ld (LVD+13),de
        ld a,l
        ld (LVD+16),a
        ret
cg_bounds:                      ; (M6a3) DE = the first world line a box may take, BC = past its last: the view's lines,
        ld a,(CG_RING)          ; v_eby + 7 to + PLAY_H - 1 (cg_view: is it in view), else the rows the ring holds,
        or a                    ; dr0-dr1 (the map's line 16 r is the world's 256 + 16 r): a cage is not cut again at
        jr nz,cgb_r             ; every 2 px the camera moves (17 of M6a2's 66 jobs in rides were the other cage's)
        ld hl,(v_eby)
        ld de,7
        add hl,de
        ex de,hl
        ld hl,PLAY_H
        add hl,de
        ld b,h
        ld c,l
        ret
cgb_r:
        ld a,(dr1)
        inc a
        call cg_r16
        ld b,h
        ld c,l
        ld a,(dr0)
        call cg_r16
        ex de,hl
        ret
cg_r16:                         ; HL = 256 + 16 A
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        inc h
        ret

cv_page:                        ; DE = the page's first map x for the lift, BC = past its last: the V9938's page
        ld a,(is9958)           ; shown; the V9958's columns drawn within [cx - 1, cx + 17], v58_columns' range
        or a
        jr z,cvp38
        call cx_of
        ld c,a
        add a,17
        ld b,a
        ld a,c
        or a
        jr z,cvp1
        dec a
cvp1:
        ld c,a                  ; C = cx - 1, B = cx + 17
        ld a,(col_lo)
        cp c
        jr c,cvp2
        ld c,a
cvp2:
        ld a,(col_hi)
        cp b
        jr nc,cvp3
        ld b,a
cvp3:
        ld a,c
        call cv_x16
        ex de,hl
        ld a,b
        inc a
        call cv_x16
        ld b,h
        ld c,l
        ret
cvp38:
        ld de,(d_base)
        ld hl,256
        add hl,de
        ld b,h
        ld c,l
        ret
cv_x16:                         ; HL = A x 16
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ret

cv_obst:                        ; the job's box none when it meets the mover's picture drawn, a grenade's, the crates'
        ld de,(bk_dx)           ; explosion's or the flying drum's (msx/liftvdp.asm lv_obst, msx/drum6.asm df_obst)
        ld a,d
        and e
        inc a
        jr z,cvo1
        ld a,(bk_dw)
        ld b,a
        ld a,(bk_dy)
        ld c,a
        ld a,(bk_dh)
        call cv_rm
        jr nz,cvo_no
cvo1:
        ld hl,gn_s
        call cvo_gn
        jr nz,cvo_no
        ld hl,gn_s+GS_LEN
        call cvo_gn
        jr nz,cvo_no
        ld a,(ED_PH+2)          ; (bm_on, msx/boom.asm: its box at ED_PH + 3, + 5)
        or a
        jr z,cvo2
        ld de,(ED_PH+3)
        ld a,(ED_PH+5)
        ld c,a
        ld b,BM_W
        ld a,BM_H
        call cv_rm
        jr nz,cvo_no
cvo2:
        ld a,(DF_ANY)           ; (the drum's picture drawn: H_BLK + SDO_DF)
        or a
        ret z
        ld de,(H_BLK+SDO_DF)
        ld a,d
        and e
        inc a
        ret z
        ld a,(H_BLK+SDO_DF+3)
        ld b,a
        ld a,(H_BLK+SDO_DF+2)
        ld c,a
        ld a,DF_H
        call cv_rm
        ret z
cvo_no:
        xor a
        ld (LVD+16),a
        ret
cvo_gn:                         ; HL -> a grenade's slot: NZ when its box drawn meets the job's box
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        and e
        inc a
        ret z
        ld c,(hl)
        ld b,GN_BW
        ld a,GN_BH
cv_rm:                          ; DE = a box's map x, B its width, C its first page line, A its lines: NZ when it
        ld h,a                  ; meets the job's box (lines modulo 256)
        ld a,(LVD+17)
        ld l,a
        ld a,(LVD+15)
        neg
        add a,c                 ; (its line - the job's)
        cp l
        jr c,cvr_x
        neg
        cp h
        jr nc,cvr_no
cvr_x:
        ld hl,(LVD+13)
        or a
        sbc hl,de
        jr c,cvr_l
        ld a,h                  ; (the job's box right of its x: within its width?)
        or a
        jr nz,cvr_no
        ld a,l
        cp b
        jr cvr_c
cvr_l:
        ld a,l                  ; (left of it: its x within the job's box?)
        cpl
        ld l,a
        ld a,h
        cpl
        ld h,a
        inc hl
        ld a,h
        or a
        jr nz,cvr_no
        ld a,(LVD+16)
        ld h,a
        ld a,l
        cp h
cvr_c:
        jr nc,cvr_no
        or 1
        ret
cvr_no:
        xor a
        ret

cv_union:                       ; the job's union (LVD+5 on) of the box drawn and the job's box (width 0: none): NZ
        ld a,(LVD+3)            ; when over the scratch
        or a
        jr nz,cvu_d
        ld hl,(LVD+13)          ; (none drawn: the job's box)
        ld a,(LVD+16)
        ld b,a
        ld a,(LVD+15)
        ld c,a
        ld a,(LVD+17)
        jr cvu_set
cvu_d:
        ld a,(LVD+16)
        or a
        jr nz,cvu_two
        ld hl,(LVD)             ; (none wanted: the box drawn)
        ld a,(LVD+3)
        ld b,a
        ld a,(LVD+2)
        ld c,a
        ld a,(LVD+4)
cvu_set:                        ; HL = its map x, B its width, C its first line, A its lines
        ld (LVD+5),hl
        ld e,a
        ld a,c
        ld (LVD+7),a
        ld a,b
        ld (LVD+8),a
        jr cvu_chk
cvu_two:
        ld hl,(LVD)             ; the right: the farther of the two
        ld a,(LVD+3)
        call cvu_r
        push de
        ld hl,(LVD+13)
        ld a,(LVD+16)
        call cvu_r
        pop hl
        or a
        sbc hl,de
        add hl,de
        jr nc,cvu1
        ex de,hl
cvu1:
        push hl                 ; (SP) = past the right
        ld hl,(LVD)             ; the left: the nearer
        ld de,(LVD+13)
        or a
        sbc hl,de
        add hl,de
        jr c,cvu2
        ex de,hl
cvu2:
        ld (LVD+5),hl
        ex de,hl
        pop hl
        or a
        sbc hl,de
        ld a,h
        or a
        jr nz,cvu_big
        ld a,l
        ld (LVD+8),a
        ld a,(LVD+2)            ; the lines: from the higher box's line (modulo 256) to the lower end
        ld b,a
        ld a,(LVD+15)
        sub b                   ; (the job's line - the drawn's)
        cp 128
        jr c,cvu3
        neg                     ; (the job's higher: the drawn's end from its line)
        ld b,a
        ld a,(LVD+4)
        add a,b
        jr c,cvu_big
        ld c,a
        ld a,(LVD+17)           ; (the job's end)
        ld hl,LVD+15
        jr cvu4
cvu3:
        ld b,a                  ; (the drawn's higher or level: the job's end from its line)
        ld a,(LVD+17)
        add a,b
        jr c,cvu_big
        ld c,a
        ld a,(LVD+4)            ; (the drawn's end)
        ld hl,LVD+2
cvu4:
        cp c                    ; the union's lines: the farther end
        jr nc,cvu5
        ld a,c
cvu5:
        ld e,a
        ld a,(hl)               ; its first line: the higher box's
        ld (LVD+7),a
cvu_chk:                        ; E = the lines
        ld a,e
        ld (LVD+9),a
        cp CG_SH+1
        jr nc,cvu_big
        ld a,(LVD+8)
        cp CG_SW+1
        jr nc,cvu_big
        xor a
        ret
cvu_big:
        or 1
        ret
cvu_r:                          ; HL = a map x, A = a width: DE = past its right
        ld e,a
        ld d,0
        add hl,de
        ex de,hl
        ret

; --- its job (C = ed_job - 72, from msx/liftvdp.asm lv_step through fx_far)
x_cg_step:
        ld a,c
        or a
        jr z,cj0
        dec a
        jr z,cj1
        dec a
        jp z,cj2
        dec a
        jp z,cj3
        dec a
        jp z,cj4
        dec a
        jp z,cj5
        jp cj6
cj0:                            ; 72: the page shown under the union into the scratch
        ld a,1
        ld c,0
        call cj_ucopy
        call cj0_cut            ; Z: no line outside the box drawn
        jr z,cj0n
        call cg_copy
        ret nc
cj0n:
        ld a,LV_JOB+1
        ld (ed_job),a
        ret
cj0_cut:                        ; the box drawn with the union's columns: gc_y, gc_h, gc_oy cut to the union's lines
        ld a,(LVD+3)            ; outside it, Z when none (73 lays its cache over the box drawn); the whole union
        or a                    ; when the job's box sticks out both above and below it
        jr z,cjc_all
        ld hl,LVD+8
        cp (hl)
        jr nz,cjc_all
        ld hl,(LVD)
        ld de,(LVD+5)
        or a
        sbc hl,de
        jr nz,cjc_all
        ld a,(LVD+7)            ; t = the drawn's line - the union's, b = the union's lines - t - the drawn's lines
        ld b,a
        ld a,(LVD+2)
        sub b
        ld c,a                  ; C = t
        ld a,(LVD+4)
        add a,c
        ld b,a                  ; B = t + the drawn's lines
        ld a,(LVD+9)
        sub b                   ; A = b
        jr z,cjc_top
        ld e,a
        ld a,c
        or a
        jr nz,cjc_all           ; (both)
        ld a,(LVD+7)            ; (below it: from the union's line + B, the scratch's line CG_SY + B)
        add a,b
        ld (gc_y),a
        ld a,e
        ld (gc_h),a
        ld c,b
        ld b,0
        ld hl,CG_SY
        add hl,bc
        ld (gc_oy),hl
        or 1
        ret
cjc_top:
        ld a,c                  ; (above it: the union's first t lines; none: Z)
        or a
        ret z
        ld (gc_h),a
        ret
cjc_all:
        or 1
        ret
cj1:                            ; 73: the box drawn's background from its cache over it (HMMM: even sides)
        ld a,LV_JOB+2
        ld (ed_job),a
        ld a,(LVD+3)
        or a
        ret z
        ld hl,(LVD)
        ld a,(LVD+2)
        call cj_sxy
        ld a,(LVD+11)           ; (the cache's line: its origin's, lines trimmed off the top skipped)
        add a,CG_CY-512
        ld h,a
        call cg_cx
        ld l,a
        ld a,(LVD+3)
        ld c,a
        ld a,(LVD+4)
        ld b,a
        ld a,0D0h               ; (HMMM)
        jp cv_cmd
cj2:                            ; 74: the job's box's background into the cache
        xor a                   ; (75's first piece next)
        ld (gn_part),a
        ld a,LV_JOB+3
        ld (ed_job),a
        ld a,(LVD+16)
        or a
        jr nz,cj2a
        ld a,LV_JOB+4           ; (none wanted: no picture)
        ld (ed_job),a
        ret
cj2a:
        ld hl,(LVD+13)
        ld a,(LVD+15)
        call cj_sxy
        ex de,hl
        call cg_cx
        ld e,a
        ld d,CG_CY-512
        ld a,(LVD+16)
        ld c,a
        ld a,(LVD+17)
        ld b,a
        ld a,0D0h
        jp cv_cmd
cj3:                            ; 75: the picture by its rectangles (cg_pcs, tools/msxcage.py: 908 of its 2,560 pixels),
        ld a,LV_JOB+4           ; one LMMM TIMP a call (gn_part: the next), each cut to the job's box (CG2+5-+8, map 6's
        ld (ed_job),a           ; free bytes there: its picture rows and columns, from and past)
        ld hl,(LVD+13)          ; the first column: the farther of the box's left and the picture's
        ld de,(LVD+19)
        or a
        sbc hl,de
        add hl,de
        jr nc,cj3a
        ex de,hl
cj3a:
        push hl
        ld hl,(LVD+19)          ; past the last: the nearer of the box's right and the picture's
        ld de,32
        add hl,de
        ex de,hl
        ld hl,(LVD+13)
        ld a,(LVD+16)
        ld c,a
        ld b,0
        add hl,bc
        or a
        sbc hl,de
        add hl,de
        jr c,cj3b
        ex de,hl
cj3b:
        pop de                  ; DE = its first column's map x, HL = past its last
        or a
        sbc hl,de
        jp c,cj3e
        jp z,cj3e
        ld c,l                  ; C = its width
        ex de,hl
        ld de,(LVD+19)
        or a
        sbc hl,de
        ld a,l                  ; its first column in the picture
        ld (CG2+7),a
        add a,c
        ld (CG2+8),a
        ld a,(LVD+18)           ; its first row: the job's line - the picture's row 0's
        neg
        ld hl,LVD+15
        add a,(hl)
        ld (CG2+5),a
        ld hl,LVD+17
        add a,(hl)
        ld (CG2+6),a
cj3n:
        ld a,(gn_part)          ; the next rectangle with pixels in the box
        cp CGP_N
        jr nc,cj3e
        inc a
        ld (gn_part),a
        dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,cg_pcs
        add hl,de
        ld a,(CG2+5)            ; its rows: from the farther first, to the nearer end
        ld b,(hl)
        cp b
        jr nc,cj3r1
        ld a,b
cj3r1:
        ld e,a                  ; E = the first row
        inc hl
        ld a,b
        add a,(hl)
        ld b,a
        ld a,(CG2+6)
        cp b
        jr c,cj3r2
        ld a,b
cj3r2:
        sub e
        jr c,cj3n
        jr z,cj3n
        ld d,a                  ; D = the rows
        inc hl
        ld a,(CG2+7)            ; its columns likewise
        ld b,(hl)
        cp b
        jr nc,cj3c1
        ld a,b
cj3c1:
        ld c,a                  ; C = the first column
        inc hl
        ld a,b
        add a,(hl)
        ld b,a
        ld a,(CG2+8)
        cp b
        jr c,cj3c2
        ld a,b
cj3c2:
        sub c
        jr c,cj3n
        jr z,cj3n
        push af                 ; (the columns)
        push de                 ; (the rows, the first row)
        push bc                 ; (the first column)
        ld l,c
        ld h,0
        ld de,(LVD+19)
        add hl,de               ; HL = its map x
        pop bc
        pop de
        push de
        push bc
        ld a,(LVD+18)
        add a,e                 ; A = its page line
        call cj_sxy
        pop bc
        pop hl                  ; H = the rows, L = the first row
        ld a,l
        add a,CG_PY-512
        ld b,h
        ld h,a
        ld l,c
        pop af
        ld c,a
        ld a,(gn_part)          ; (rectangles left: 75 again, the empty ones passed then)
        cp CGP_N
        jr nc,cj3x
        ld a,LV_JOB+3
        ld (ed_job),a
cj3x:
        ld a,098h               ; (LMMM TIMP)
        jr cv_cmd
cj3e:
        xor a                   ; (done: 76 next, gn_part 0 for its copy)
        ld (gn_part),a
        ret
cv_cmd:                         ; page 2 to page 2: L = SX, H = SY - 512, E = DX, D = DY - 512, C = NX, B = NY, A = the
        ld (cmd_p+14),a         ; command
        ld a,l
        ld (cmd_p),a
        ld a,h
        ld (cmd_p+2),a
        ld a,e
        ld (cmd_p+4),a
        ld a,d
        ld (cmd_p+6),a
        ld a,c
        ld (cmd_p+8),a
        ld a,b
        ld (cmd_p+10),a
        ld a,2
        ld (cmd_p+3),a
        ld (cmd_p+7),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld hl,cmd_p
        jp vdp_cmd_go
cg_cx:                          ; A = the block's cache x (LVD+12 bit 7)
        ld a,(LVD+12)
        rlca
        ld a,CG_CX0
        ret nc
        ld a,CG_CX1
        ret
cj_sxy:                         ; HL = a box's map x, A = its page line: E = its x in the scratch, D = its line - 512
        push bc                 ; (BC kept)
        ld c,a
        ld de,(LVD+5)
        or a
        sbc hl,de
        ld a,l
        add a,CG_SX
        ld e,a
        ld a,(LVD+7)
        neg
        add a,c
        add a,CG_SY-512
        ld d,a
        pop bc
        ret
cj4:                            ; 76: the scratch onto the page being built (none when the build is parked before
        ld a,(LVD+9)            ; the union's lines: its bands to come copy them from the page shown)
        ld c,a
        ld a,(LVD+7)
        ld e,a
        ld a,FAR5_BANK
        ld hl,x5_bpskip
        call fx_far
        jr c,cj4s
        xor a
        ld c,1
        call cj_ucopy
        call cg_copy
        ret nc
cj4s:
        ld a,LV_JOB+5
        ld (ed_job),a
        ret
cj5:                            ; 77: then onto the page shown
        xor a
        ld c,0
        call cj_ucopy
        call cg_copy
        ret nc
        ld a,LV_JOB+6
        ld (ed_job),a
        ret
cj6:                            ; 78: drawn: the job's box (width 0: none), the picture's line, the cache's origin 0
        ld hl,LVD+13
        ld de,LVD
        ld bc,5
        ldir
        ld a,(LVD+18)
        ld (LVD+10),a
        xor a
        ld (LVD+11),a
        ld (ed_job),a
        ld a,(CG_VJ)            ; (M6a3) a moving cage's job's span
        or a
        jr z,cj6a
        ld a,(CG_JT)
        ld c,a
        ld a,(CG_T)
        sub c
        cp 13
        jr c,cj6b
        ld a,12
cj6b:
        ld hl,CG_MS
        call cg_ema
cj6a:
        call cg_any
        ld a,FAR5_BANK
        ld hl,bp_out5
        jp fx_far
cg_any:                         ; LV_ANY: a block's picture drawn (no job runs)
        ld a,(CG2+3)
        ld hl,LVD+3
        or (hl)
        ld (LV_ANY),a
        ret
cg_copy:                        ; FAR5's vm_copy (gc_*): NC called again for its next part
        ld a,FAR5_BANK
        ld hl,vm_copy5
        jp fx_far
cj_ucopy:                       ; gc_* for the union and the scratch: A = the direction, C = the page
        ld (gc_dir),a
        ld a,c
        ld (gc_pg),a
        ld hl,(LVD+5)
        ld (gc_x),hl
        ld a,(LVD+7)
        ld (gc_y),a
        ld a,(LVD+8)
        ld (gc_w),a
        ld a,(LVD+9)
        ld (gc_h),a
        ld a,CG_SX
        ld (gc_ox),a
        ld hl,CG_SY
        ld (gc_oy),hl
        ret

; --- x_cg_trim (msx/vscroll_far.asm lv_trim, every map; C = the row a row job is about to draw): each lift's box drawn
; (LVD; map 6's CG2 too) leaves that ring row's lines, its cache's origin (+11) moving with its top; none left: none
; drawn. No job runs then (feed_step feeds edf before the rows)
x_cg_trim:
        ld a,c
        and 15
        add a,a
        add a,a
        add a,a
        add a,a
        ld c,a                  ; C = the ring row's first page line
        push ix
        ld ix,LVD
        ld a,(lf_n)             ; (maps 6-7's cages: both blocks; lf_n 0: LF_RAM+1 means nothing)
        or a
        jr z,ctr9
        ld a,(LF_RAM+1)
        dec a
        jr nz,ctr9
        call ctr_one
        ld ix,CG2
        call ctr_one
        pop ix
        jp cg_any
ctr9:                           ; (M6a5b) no cage: F7b's lv_trim, main's: LV_ANY cleared only when the box drawn
        ld a,(ix+3)             ; goes, never when none was drawn (map 3's slabs hold it at 1 with no lift drawn:
        or a                    ; msx/far17.asm; M6a2's clear on every row job dropped it there)
        jr z,ctr10
        call ctr_one
        ld a,(LVD+3)
        or a
        jr nz,ctr10
        ld (LV_ANY),a           ; (the box drawn gone: none)
ctr10:
        pop ix
        ret
ctr_one:                        ; IX -> a block's box drawn, C = the row's first line (kept)
        ld a,(ix+3)
        or a
        ret z                   ; (none drawn; 0 in maps without lifts)
        ld a,(ix+2)
        sub c
        cp 16
        jr nc,ctr_b
        neg                     ; its top in the row: 16 - (line - C) lines out at the top
        add a,16
        ld b,a
        ld a,(ix+4)
        sub b
        jr c,ctr_gone
        jr z,ctr_gone
        ld (ix+4),a
        ld a,(ix+2)
        add a,b
        ld (ix+2),a
        ld a,(ix+11)
        add a,b
        ld (ix+11),a
        ret
ctr_b:
        ld a,(ix+4)             ; its last line in the row: (last - C) + 1 lines out at the bottom
        ld b,a
        ld a,(ix+2)
        add a,b
        dec a
        sub c
        cp 16
        ret nc
        inc a
        ld e,a
        ld a,b
        sub e
        jr c,ctr_gone
        jr z,ctr_gone
        ld (ix+4),a
        ret
ctr_gone:
        ld (ix+3),0
        ret
