; msx/magfast.asm (included by msx/far14.asm after msx/magvdp.asm, MG_SLIDE builds only; MAG9-S, 2026-11-29): which
; moves of map 4's magnets the strips draw (msx/magfast.inc), tried at the picture's hold and at the tick's job start;
; the strips and the drawing are FAR12's (msx/magfast12.asm, FAR14's room: its code ends below B800h).
        include "magfast.inc"
        if (MF_PX-MV_PX) | (MF_PY-MV_PY) | (MF_CX-MV_CX)
        error "msx/magfast.asm: msx/magfast.inc's pictures are not msx/magvdp.asm's"
        endif

mf_all:                         ; (x_mv_hold's start) each magnet the strips can draw, drawn now
        ld a,(is9958)
        or a
        ret z
        ld a,(ed_job)
        or a
        jr z,mfa0
        sub PM_JOB
        cp 8
        ret nc                  ; (jobs other than the presses': as before)
mfa0:
        ld hl,(PMB)             ; (PMB and the lift's box are the presses' and the lift's while their jobs run)
        push hl
        ld hl,(PMB+2)
        push hl
        ld hl,(PMB+4)
        push hl
        ld hl,(PMB+6)
        push hl
        ld hl,(LVD+13)
        push hl
        ld hl,(LVD+15)
        push hl
        ld a,(LVD+17)
        push af
        push ix
        push iy
        call mv_dfx
        call mv_page            ; (mv_scan's MGJ+0-5: the page's map x, the view's rows)
        ld (MGJ),de
        ld (MGJ+2),hl
        ld hl,(v_eby)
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
        ld b,0
mfa1:
        push bc
        xor a
        call mf_one
        pop bc
        inc b
        ld a,b
        cp 3
        jr c,mfa1
        pop iy
        pop ix
        pop af
        ld (LVD+17),a
        pop hl
        ld (LVD+15),hl
        pop hl
        ld (LVD+13),hl
        pop hl
        ld (PMB+6),hl
        pop hl
        ld (PMB+4),hl
        pop hl
        ld (PMB+2),hl
        pop hl
        ld (PMB),hl
        ret

mf_tick:                        ; (x_mv_tick, mv_scan's NZ: B = the magnet, ed_job 0) its job, unless the strips will
        ld a,(is9958)           ; draw it at the picture
        or a
        jp z,mv_go
        push bc
        ld a,1
        call mf_one
        pop bc
        ret z
        jp mv_go

mf_one:                         ; A = 1 only tried, 0 drawn; B = a magnet (MGJ+0-5 set): Z when the strips draw it
        push af
        push bc
        ld a,FAR12_BANK
        ld hl,mfh12
        call fx_far             ; (the slots held once a map, CS and JP)
        pop bc
        pop af
        ld (MF_ST+27),a
        ld a,b
        ld (MF_M),a
        call mv_ixb
        ld a,(DF_ANY)
        ld hl,ED_PH+2
        or (hl)
        jp nz,mft_no            ; (a flying drum or the crates' explosion: the bands draw them)
        ld a,(ix+MG_ST)
        dec a
        cp 2
        jp nc,mft_no            ; (live and moving only)
        call mv_want            ; D, E; NZ: it wants a job
        jp z,mft_no
        ld a,e
        or a
        jp z,mft_no
        ld a,d
        and 7
        cp 7
        jp nz,mft_no            ; (all three columns in the page)
        ld (MF_D),a
        ld a,e
        ld (MF_E),a
        ld a,(ix+MG_DY)
        or a
        jp z,mft_no             ; (none drawn)
        call mf_dok
        or a
        jp z,mft_no             ; (the whole picture: the jobs')
        ld a,(MF_E)
        sub (ix+MG_DY)
        jp z,mft_no
        ld c,a
        and 3
        jp nz,mft_no
        ld a,c
        bit 7,a
        jr z,mft1
        neg
mft1:
        cp 49
        jp nc,mft_no            ; (CS holds 64 lines: a move of 48 at most)
        ld l,(ix+MG_DY)
        ld h,0
        ld de,224
        add hl,de
        ld (MF_A),hl
        ld a,(MF_E)
        ld l,a
        ld h,0
        add hl,de
        ld (MF_B),hl
        ld a,(MGJ+4)
        cp MF_L0/16
        jp c,mft_no             ; (the strips start at row 18)
        call mv_x16
        ld (MF_T),de
        ld hl,(MF_A)
        ld de,(MF_B)
        call mv_min             ; HL = the lesser, DE = the greater
        push de
        ld de,(MF_T)
        or a
        sbc hl,de
        pop de
        jp c,mft_no             ; (both bottoms within the view: the rest cut at its first row's line)
        ld hl,MF_L1
        or a
        sbc hl,de
        jp c,mft_no             ; (and above the strips' end)
        push de
        ld a,(MGJ+5)
        call mv_x16
        ld hl,15
        add hl,de
        pop de
        or a
        sbc hl,de
        jp c,mft_no             ; (and within the view's last row)
        ld l,(ix+MG_X)
        ld h,(ix+MG_X+1)
        ld de,-263
        add hl,de
        call mv_row16           ; A = the chain's column C
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        and 1
        ld (MF_P),a             ; (the V9958's ring: map x mod 512, page 0 or 1)
        ld a,l
        cp 8
        jp c,mft_no
        cp 233
        jp nc,mft_no            ; (the 32 px within one page)
        ld (MF_X),a
        ld hl,00FFh             ; mv_go's box: the rows of both pictures, column C - 1's x, 48 px
        ld a,(MF_E)
        call mv_rr
        ld a,(ix+MG_DY)
        call mv_rr
        ld a,h
        cp l
        jp c,mft_no
        ld (MF_HL),hl
        ld l,(ix+MG_X)
        ld h,(ix+MG_X+1)
        ld de,-279
        add hl,de
        ld (LVD+13),hl
        ld hl,(MF_HL)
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
        jp z,mft_no
        ld hl,(LVD+13)
        ld b,a
        ld a,(LVD+17)
        ld e,a
        ld a,(LVD+15)
        call fo_jmeet
        jp nz,mft_no
        ld a,(MF_M)             ; the strips: magnets 0 and 2 at x 32, magnet 1 at x 80
        ld c,0
        ld e,32
        dec a
        jr nz,mft2
        ld c,3
        ld e,80
mft2:
        ld a,e
        ld (MF_G),a
        ld a,c
        ld (MF_K),a
        ld a,FAR12_BANK
        ld hl,mfu12
        call fx_far             ; HL = the 30 words' sum
        ld a,(MF_K)
        ld e,a
        ld d,0
        push hl
        ld hl,MF_ST
        add hl,de
        ld a,(MF_M)
        cp (hl)
        jr nz,mft_cmp
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        push hl
        or a
        sbc hl,de
        jr z,mft_ok
mft_cmp:
        push ix
        push iy
        ld a,FAR12_BANK
        ld hl,mfc12
        call fx_far
        pop iy
        pop ix
        ld a,(MF_K)
        ld e,a
        ld d,0
        ld hl,MF_ST
        add hl,de
        ld a,(MF_M)
        ld (hl),a
        inc hl
        pop de
        push de
        ld (hl),e
        inc hl
        ld (hl),d
mft_ok:
        pop hl
        ld a,(MF_ST+27)
        or a
        jr z,mft_dr
        xor a                   ; (only tried: Z, the strips will draw it at the picture)
        ret
mft_dr:
        ld a,(MF_B)
        and 12
        ld (MF_PH),a
        push ix
        push iy
        ld a,FAR12_BANK
        ld hl,mfd12
        call fx_far
        pop iy
        pop ix
        ld hl,(MF_HL)           ; mv_go's state: the picture at its y, its rows and columns
        ld (iy+0),h
        ld a,(MF_E)
        ld (ix+MG_DY),a
        ld a,(MF_D)
        rrca
        rrca
        rrca
        or l
        ld (ix+MG_DC),a
        xor a
        ret
mft_no:
        or 1
        ret


mf_dok:                         ; msx/magvdp.asm mv_dok's test without MG_SLIDE's jump (IX, IY, D, E as mv_want leaves them):
        ld a,(ix+MG_DC)         ; A = 80h when the page holds the old picture whole: every column the page holds
        rlca                    ; drawn, every row of the old picture in view drawn
        rlca
        rlca
        and 7
        cpl
        and d
        jr nz,mfk_f
        push de
        ld hl,00FFh
        ld a,(ix+MG_DY)
        call mv_rr
        pop de
        ld a,(ix+MG_DC)
        and 1Fh
        ld b,a
        ld a,l
        cp b
        jr c,mfk_f
        ld a,(iy+0)
        cp h
        jr c,mfk_f
        ld a,80h
        ret
mfk_f:
        xor a
        ret
