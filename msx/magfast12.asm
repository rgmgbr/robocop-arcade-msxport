; msx/magfast12.asm (included by msx/far12.asm, MG_SLIDE builds only; MAG9-S, 2026-11-29): map 4's magnets' strips and
; their moves (msx/magfast.inc), called from FAR14's msx/magfast.asm through fx_far (IX -> the magnet's slot).
        include "magfast.inc"
MFX_X:     equ 4               ; (msx/magnet.asm MG_X)

mf_r16:                        ; A = HL / 16 (msx/magvdp.asm mv_row16's)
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
mf_max:                        ; HL = the greater of HL and DE (msx/magvdp.asm mv_max's)
        or a
        sbc hl,de
        add hl,de
        ret nc
        ex de,hl
        ret
mf_min:                        ; HL = the lesser of HL and DE, DE the other (msx/magvdp.asm mv_min's)
        or a
        sbc hl,de
        add hl,de
        ret c
        ex de,hl
        ret

; --- the slots, CS and JP (once a map: tc_init frees the slots at each map's start)
mf_hold:
        ld a,(tc_ref+16*6+2)
        cp 2
        ret z
        ld b,16*6
mfh1:
        ld c,2
mfh2:
        ld a,b
        add a,c
        call mf_slot
        inc c
        ld a,b
        cp 16*8
        ld a,c
        jr c,mfh4               ; (rows 6-7: columns 2-15)
        ld d,a
        ld a,b
        cp 16*10
        ld a,d
        jr c,mfh3               ; (rows 8-9: 2-8)
        cp 8                    ; (rows 10-15: 2-7)
        jr c,mfh2
        jr mfh5
mfh3:
        cp 9
        jr c,mfh2
        jr mfh5
mfh4:
        cp 16
        jr c,mfh2
mfh5:
        ld a,b
        add a,16
        ld b,a
        jr nc,mfh1
        ld a,0FFh
        ld (MF_ST),a
        ld (MF_ST+3),a
        ld b,4                  ; CS: the cell's px 6-9, 4 times
        ld hl,MF_CSY
mfh6:
        push bc
        push hl
        ld (MF_BLK+6),hl
        ld hl,MF_CX+6
        ld (MF_BLK+0),hl
        ld hl,MF_PY
        ld (MF_BLK+2),hl
        ld hl,MF_CSX
        ld (MF_BLK+4),hl
        ld hl,4
        ld (MF_BLK+8),hl
        ld hl,16
        ld (MF_BLK+10),hl
        call mf_hmmm
        pop hl
        ld de,16
        add hl,de
        pop bc
        djnz mfh6
        ld hl,MF_CX+4           ; JP: px 4-5, then px 10-11
        ld de,MF_JPX
        call mf_jp
        ld hl,MF_CX+10
        ld de,MF_JPX+2
mf_jp:
        ld (MF_BLK+0),hl
        ld (MF_BLK+4),de
        ld hl,MF_PY
        ld (MF_BLK+2),hl
        ld hl,MF_JPY
        ld (MF_BLK+6),hl
        ld hl,2
        ld (MF_BLK+8),hl
        ld hl,16
        ld (MF_BLK+10),hl
        jp mf_hmmm

mf_slot:                        ; A = a slot: held (tc_ref 2), its tile forgotten (msx/bikevdp.asm bk_slot's; BC kept)
        push bc
        ld l,a
        ld h,0
        ld de,tc_ref
        add hl,de
        ld (hl),2
        ld l,a
        ld h,0
        add hl,hl
        ld de,tc_tile
        add hl,de
        ld e,(hl)
        ld (hl),0FFh
        inc hl
        ld d,(hl)
        ld (hl),0FFh
        ld a,e
        and d
        inc a
        jr z,mfs1
        ld hl,tc_slot
        add hl,de
        ld (hl),0FFh
mfs1:
        pop bc
        ret

; --- the commands (MF_BLK: R#32-R#46; the VDP waited for, then vdp_cmd_go)
mf_hmmd:                        ; HMMM, DIY
        ld a,08h
        jr mf_iss
mf_hmmm:
        xor a
mf_iss:
        ld (MF_BLK+13),a
        ld a,0D0h
mf_go:
        ld (MF_BLK+14),a
        xor a
        ld (MF_BLK+12),a
        ld hl,MF_BLK
        jp vdp_cmd
mf_lmmt:                        ; LMMM TIMP
        xor a
        ld (MF_BLK+13),a
        ld a,098h
        jr mf_go

; --- the strips: BG from the tiles, PS from BG and JP (75 commands)
mf_word:                        ; B = the part (0-2: columns C - 1 to C + 1), C = the row less 18: DE = its map word
        ld a,c
        add a,MF_L0/16
        push af
        ld l,(ix+MFX_X)
        ld h,(ix+MFX_X+1)
        ld de,-279
        add hl,de
        call mf_r16
        add a,b
        add a,a
        ld c,a
        ld b,0
        pop af
        jp map_word

mf_sum:                         ; HL = the 30 words' sum (rotated, order kept)
        ld hl,0
        ld c,0
mfu1:
        ld b,0
mfu2:
        push bc
        push hl
        call mf_word
        pop hl
        ld a,l
        xor e
        ld l,a
        ld a,h
        xor d
        ld h,a
        add hl,hl
        jr nc,mfu3
        inc l
mfu3:
        pop bc
        inc b
        ld a,b
        cp 3
        jr c,mfu2
        inc c
        ld a,c
        cp 10
        jr c,mfu1
        ret

mf_comp:
        ld c,0
mfc1:
        ld b,0
mfc2:
        push bc
        call vdp_wait           ; (tc_get may write a tile by the CPU)
        pop bc
        push bc
        call mf_word
        ld a,d
        and 1
        ld d,a
        call tc_get             ; A = its slot
        pop bc
        push bc
        ld l,a
        and 0F0h
        ld (MF_BLK+2),a         ; SY = 512 + 16 (slot / 16)
        ld a,2
        ld (MF_BLK+3),a
        ld a,l
        rlca
        rlca
        rlca
        rlca
        and 0F0h
        ld l,a
        ld a,b
        or a
        ld a,l
        jr nz,mfc3
        add a,8                 ; (column C - 1: its right half)
mfc3:
        ld (MF_BLK+0),a
        ld a,b
        ld e,8
        ld d,0
        or a
        jr z,mfc4
        ld e,16
        ld d,8
        dec a
        jr z,mfc4
        ld e,8
        ld d,24
mfc4:
        ld a,(MF_G)
        add a,d
        ld (MF_BLK+4),a
        ld a,e
        ld (MF_BLK+8),a
        xor a
        ld (MF_BLK+1),a
        ld (MF_BLK+5),a
        ld (MF_BLK+9),a
        ld (MF_BLK+11),a
        ld a,16
        ld (MF_BLK+10),a
        ld a,c
        rlca
        rlca
        rlca
        rlca
        ld l,a
        ld h,0
        ld de,MF_VY
        add hl,de
        ld (MF_BLK+6),hl
        call mf_hmmm
        pop bc
        inc b
        ld a,b
        cp 3
        jr c,mfc2
        inc c
        ld a,c
        cp 10
        jr c,mfc1
        ld a,(MF_G)             ; PS's phase 0: BG's px 12-13 and 18-19 (the chain column's 4-5 and 10-11)
        ld c,a
        add a,12
        ld b,a
        ld a,c
        add a,32
        ld c,a
        call mf_ps0
        ld a,(MF_G)
        ld c,a
        add a,18
        ld b,a
        ld a,c
        add a,34
        ld c,a
        call mf_ps0
        ld b,3                  ; phases 1-3: its copies
mfc5:
        push bc
        call mf_full
        ld a,(MF_G)
        add a,32
        ld (MF_BLK+0),a
        ld e,a
        ld a,b
        add a,a
        add a,a
        add a,e
        ld (MF_BLK+4),a
        ld a,4
        ld (MF_BLK+8),a
        call mf_hmmm
        pop bc
        djnz mfc5
        ld b,0                  ; the joints: JP's rows 12-14 at each phase's rows 12 (lines 16 q + 4 p)
mfc6:
        ld c,0
mfc7:
        push bc
        ld hl,MF_JPX
        ld (MF_BLK+0),hl
        ld hl,MF_JPY+12
        ld (MF_BLK+2),hl
        ld a,b
        add a,a
        add a,a
        ld e,a
        ld a,(MF_G)
        add a,32
        add a,e
        ld (MF_BLK+4),a
        xor a
        ld (MF_BLK+5),a
        ld a,c
        rlca
        rlca
        rlca
        rlca
        add a,e
        ld l,a
        ld h,0
        ld de,MF_VY
        add hl,de
        ld (MF_BLK+6),hl
        ld hl,4
        ld (MF_BLK+8),hl
        ld hl,3
        ld (MF_BLK+10),hl
        call mf_lmmt
        pop bc
        inc c
        ld a,c
        cp 10
        jr c,mfc7
        inc b
        ld a,b
        cp 4
        jr c,mfc6
        ret
mf_ps0:                         ; B = SX, C = DX: 2 px x 160 lines from MF_VY
        call mf_full
        ld a,b
        ld (MF_BLK+0),a
        ld a,c
        ld (MF_BLK+4),a
        ld a,2
        ld (MF_BLK+8),a
        jp mf_hmmm
mf_full:                        ; SY = DY = MF_VY, NY = 160; SX, DX, NX high bytes 0 (B, C kept)
        xor a
        ld (MF_BLK+1),a
        ld (MF_BLK+5),a
        ld (MF_BLK+9),a
        ld hl,MF_VY
        ld (MF_BLK+2),hl
        ld (MF_BLK+6),hl
        ld hl,MF_L1-MF_L0+1
        ld (MF_BLK+10),hl
        ret

; --- a move
mf_yv:                          ; HL = a map line: HL = its BG/PS line
        ld de,MF_VY-MF_L0
        add hl,de
        ret
mf_pl:                          ; HL = a map line: HL = its line in the page (its low byte, the page's 256)
        ld a,(MF_P)
        ld h,a
        ret
mf_cx:                          ; SX = DX = the column's x + 6, NX = 4
        ld a,(MF_X)
        add a,6
        ld (MF_BLK+0),a
        ld (MF_BLK+4),a
        xor a
        ld (MF_BLK+1),a
        ld (MF_BLK+5),a
        ld (MF_BLK+9),a
        ld a,4
        ld (MF_BLK+8),a
        ret

mf_draw:
        ld hl,(MF_B)
        ld de,(MF_A)
        or a
        sbc hl,de
        bit 7,h
        jr nz,mfd_up
        call mf_rest            ; (down: the union first, then the core shifted down)
        call mf_cdn
        jr mfd_ps
mfd_up:
        call mf_cup             ; (up: the core shifted up first: its source reaches the union)
        call mf_rest
mfd_ps:
        call mf_ps
        jp mf_mag

mf_rest:                        ; BG onto the union of the two pictures' lines
        ld hl,(MF_A)
        ld de,(MF_B)
        call mf_min
        push de
        ld de,-15
        add hl,de
        ld de,(MF_T)
        call mf_max             ; (cut at the view's first row's line)
        push hl
        call mf_yv
        ld (MF_BLK+2),hl
        pop hl
        push hl
        call mf_pl
        ld (MF_BLK+6),hl
        pop de
        pop hl
        or a
        sbc hl,de
        inc hl
        ld (MF_BLK+10),hl
        ld a,(MF_G)
        ld (MF_BLK+0),a
        ld a,(MF_X)
        sub 8
        ld (MF_BLK+4),a
        xor a
        ld (MF_BLK+1),a
        ld (MF_BLK+5),a
        ld (MF_BLK+9),a
        ld a,32
        ld (MF_BLK+8),a
        jp mf_hmmm

mf_cdn:                         ; down: the old core (T to A - 16) onto T + dy to B - 16 from its bottom, then CS
        ld hl,(MF_A)
        ld de,-16
        add hl,de
        ld de,(MF_T)
        or a
        sbc hl,de
        jr c,mfn_cs             ; (no old chain in view)
        inc hl
        ld (MF_BLK+10),hl
        ld hl,(MF_A)
        ld de,-16
        add hl,de
        call mf_pl
        ld (MF_BLK+2),hl
        ld hl,(MF_B)
        ld de,-16
        add hl,de
        call mf_pl
        ld (MF_BLK+6),hl
        call mf_cx
        call mf_hmmd
mfn_cs:
        ld hl,(MF_B)            ; CS onto T to T + dy - 1 (the new chain's lines at most)
        ld de,(MF_A)
        or a
        sbc hl,de
        push hl
        ld hl,(MF_B)
        ld de,-15
        add hl,de
        ld de,(MF_T)
        or a
        sbc hl,de
        pop de
        ret c
        ret z                   ; (no chain line in view)
        call mf_min
        ld (MF_BLK+10),hl
        ld a,(MF_B)
        ld b,a
        ld a,(MF_T)
        sub b
        dec a
        and 15                  ; (the cell's row at T: (T - B - 1) mod 16)
        ld l,a
        ld h,0
        ld de,MF_CSY
        add hl,de
        ld (MF_BLK+2),hl
        ld hl,(MF_T)
        call mf_pl
        ld (MF_BLK+6),hl
        call mf_cx
        ld a,MF_CSX
        ld (MF_BLK+0),a
        jp mf_hmmm

mf_cup:                         ; up: the old core (T - dy to A - 16) onto T to B - 16
        ld hl,(MF_B)
        ld de,-15
        add hl,de
        ld de,(MF_T)
        or a
        sbc hl,de
        ret c
        ret z
        ld (MF_BLK+10),hl
        ld hl,(MF_A)
        ld de,(MF_B)
        or a
        sbc hl,de
        ld de,(MF_T)
        add hl,de
        call mf_pl
        ld (MF_BLK+2),hl
        ld hl,(MF_T)
        call mf_pl
        ld (MF_BLK+6),hl
        call mf_cx
        jp mf_hmmm

mf_ps:                          ; PS's phase onto bytes 2 and 5, T to B - 12
        ld hl,(MF_B)
        ld de,-11
        add hl,de
        ld de,(MF_T)
        or a
        sbc hl,de
        ret c
        ret z
        ld (MF_BLK+10),hl
        ld hl,(MF_T)
        push hl
        call mf_yv
        ld (MF_BLK+2),hl
        pop hl
        call mf_pl
        ld (MF_BLK+6),hl
        xor a
        ld (MF_BLK+1),a
        ld (MF_BLK+5),a
        ld (MF_BLK+9),a
        ld a,2
        ld (MF_BLK+8),a
        ld a,(MF_PH)
        ld b,a
        ld a,(MF_G)
        add a,32
        add a,b
        ld (MF_BLK+0),a
        ld a,(MF_X)
        add a,4
        ld (MF_BLK+4),a
        call mf_hmmm
        ld hl,MF_BLK+0
        inc (hl)
        inc (hl)
        ld hl,MF_BLK+4
        ld a,(hl)
        add a,6
        ld (hl),a
        jp mf_hmmm

mf_mag:                         ; the magnet at B - 15 to B, cut at T: rows 0-4 LMMM TIMP, 5-14 HMMM, 15 LMMM TIMP
        ld hl,(MF_B)
        ld de,-15
        add hl,de
        ld (MF_W+16),hl         ; (its first line)
        ld de,(MF_T)
        or a
        sbc hl,de
        ld a,0
        jr nc,mfm1
        ld a,l
        neg                     ; (its first row in view)
mfm1:
        ld (MF_W+18),a
        cp 5
        jr nc,mfm2
        ld b,a
        ld a,5
        sub b
        ld c,a
        ld a,b
        ld b,098h
        call mf_mrow
mfm2:
        ld a,(MF_W+18)
        cp 5
        jr nc,mfm3
        ld a,5
mfm3:
        cp 15
        jr nc,mfm4
        ld b,a
        ld a,15
        sub b
        ld c,a
        ld a,b
        ld b,0D0h
        call mf_mrow
mfm4:
        ld a,15
        ld c,1
        ld b,098h
mf_mrow:                        ; A = the magnet's first row, C = its rows, B = the command (98h LMMM TIMP, D0h HMMM)
        push bc
        ld l,a
        ld h,0
        push hl
        ld de,MF_PY
        add hl,de
        ld (MF_BLK+2),hl
        ld hl,MF_PX
        ld (MF_BLK+0),hl
        pop de
        ld hl,(MF_W+16)
        add hl,de
        call mf_pl
        ld (MF_BLK+6),hl
        ld a,(MF_X)
        sub 8
        ld (MF_BLK+4),a
        xor a
        ld (MF_BLK+5),a
        ld (MF_BLK+11),a
        ld (MF_BLK+13),a
        ld hl,32
        ld (MF_BLK+8),hl
        pop bc
        ld a,c
        ld (MF_BLK+10),a
        ld a,b
        jp mf_go
