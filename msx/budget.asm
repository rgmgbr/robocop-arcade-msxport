; msx/budget.asm (included by msx/game.asm): the enemies' sprites and the sprite budget (8 a line,
; 32 a table).

; --- the enemies (M3): two slots, each drawn in front of RoboCop from tools/msxenemies.py's records
en_rec:                         ; IY -> the current slot's draw block: HL -> the working slot's record's m
        ld a,(st_ebank)         ; (its bank at 8000h, in DR_BANK), B = its main entries (0: a type
        or a                    ; without pictures); DR_PIC its picture. A map with EN2 (st_ebank):
        jp nz,en2_rec           ; the maps 2-7 overlay's search (msx/ramx.asm, F5a a5)
        ld a,ENE_BANK
        call map8
        ld a,(en_pal)           ; the type table: type, frames, first id (word); bit 7 set: drawn in
        cp 0Ch                  ; the object palette 12 (+$13 = 12: type $01 v3); bit 6 set: the
        ld a,(en_type)          ; frames that hold a gun with the bursts' gun (+$1E 2; the others
        jr nz,er0               ; hold the single shots' pistol, +$1E 1)
        or 080h
er0:
        ld c,a
        ld a,(en_f1e)
        cp 2
        jr nz,er_plain
        ld a,c
        or 040h
        call er_find
        jr nz,er_plain
        inc hl
        ld a,(en_frame)
        dec a
        cp (hl)                 ; frame - 1 < the frames with a gun
        dec hl
        jr c,er2
er_plain:
        ld a,c
        call er_find
        jr z,er2
        ld b,0
        ret
er_find:                        ; A = a key: Z, HL -> its type record (NZ: none)
        ld hl,08000h
        ld b,ENE_TYPES
er1:
        cp (hl)
        ret z
        inc hl
        inc hl
        inc hl
        inc hl
        djnz er1
        ret
er2:
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)               ; its first picture
        ld a,(en_frame)
        dec a
        add a,a
        ld l,a
        ld h,0
        ld a,(en_face)
        and 1
        add a,l
        ld l,a
        add hl,de               ; the picture: first + 2 (frame - 1) + facing
        if LAB == 91            ; (lab 91, never shipped: in maps 2-7 a left-facing picture is drawn as
        ld a,(st_one)           ; its right one, first + 2 (frame - 1), mirrored: F5a a4's check of the
        or a                    ; mirror against checkframe's model)
        jr nz,er_l91
        ld a,(en_face)
        and 1
        jr z,er_l91
        dec hl
        ld (iy+DR_PIC),l
        ld a,h
        or DR_MIR/256
        ld (iy+DR_PIC+1),a
        jr er_l92
er_l91:
        endif
        ld (iy+DR_PIC),l        ; (a word: ENE's ids are under 256, DR_MIR clear)
        ld (iy+DR_PIC+1),h
er_l92:
        ld e,l
        ld d,h
        add hl,hl
        add hl,de               ; 3 id
        ld de,08000h+ENE_INDEX
        add hl,de
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        add a,ENE_BANK
        call map8
        ld (iy+DR_BANK),a
        ld hl,08000h
        add hl,de
        ld b,(hl)
        inc hl                  ; -> m
        ret


; --- the sprite budget (M3 step d). The VDP shows 8 sprites on a line and drops the later ones in
; the table: the tag, the enemy, RoboCop, the bullets, then his shots. Each tick, on the window of
; the enemy's lines and the bullets', every line's sprites are counted (the shots, the tag, the
; enemy's bands, his, the bullets). Where a line of the enemy's passes 8, a pair of the enemy's in
; that band goes to its one-layer version (the pair that gains least); when the enemy has none
; left there, a shot on that line is left out for the tick. Then each bullet: over 8 on one of its
; lines, an enemy pair there goes, else a shot there, else the bullet itself for the tick. RoboCop
; never loses anything (robocop2's rule; cutting his pairs flickered his gun's shading, the look
; the user approved). Then the table's 32: the enemy's pairs, then its last rows, then the
; bullets.
bud_scan:                       ; his record (rec_n, rec_m, rec_tail): his bands (dy, rows) and pairs;
        ld a,(r_comp)           ; the enemies' anchors (their bands and pairs: en_prep)
        call rec_of             ; B = n, HL -> m
        ld a,b
        ld (rec_n),a
        inc hl
        ld ix,r_nb
        call scan_bands
        ld a,(r_hid)            ; (not drawn this tick: no bands of his)
        or a
        jr z,bsc1
        ld (r_nb),a
        xor a
        ld (r_nb),a
bsc1:
        ld iy,db_blk            ; the enemies' anchors' x on the sprite plane (its left is this tick's; the
        ld ix,(db_own0)         ; street slot's draw block from its logic block or the hostage's: en_update)
        call bsc_ax
        ld iy,db_blk+DB_LEN
        ld ix,sl_blk+SL_LEN
bsc_ax:
        ld a,(iy+DR_ON)
        or a
        ret z
        ld l,(ix+SL_X)
        ld h,(ix+SL_X+1)
        ld de,WORLD_X0
        or a
        sbc hl,de
        ld de,(spr_base)
        or a
        sbc hl,de
        ld (iy+DR_AX),l
        ld (iy+DR_AX+1),h
        ret

tail_of:                        ; HL -> main entries, B = n: HL -> after them (6 n bytes on)
        ld e,b
        ld d,0
        push hl
        ld h,d
        ld l,e
        add hl,hl
        add hl,de
        add hl,hl
        pop de
        add hl,de
        ret

scan_bands:                     ; HL -> main entries (6 bytes), B = n: (IX+0) the bands, (IX+1+2k) band
        ld (ix+0),0             ; k's dy, (IX+2+2k) its rows (the entries come band by band, 8 bands
        ld a,b                  ; at most)
        or a
        ret z
        push ix
        pop iy
        dec iy
        ld e,080h               ; (no band yet: no dy is -128)
sb1:
        ld a,(hl)
        cp e
        jr z,sb2
        ld e,a
        inc iy
        inc iy
        ld (iy+0),a
        ld (iy+1),0
        inc (ix+0)
sb2:
        inc (iy+1)
        ld a,l
        add a,6
        ld l,a
        jr nc,sb3
        inc h
sb3:
        djnz sb1
        ret

scan_tail:                      ; HL -> tail entries (5 bytes: bank, offset, band dy, rank), A = m: DE ->
        or a                    ; (band dy, rank) each
        ret z
        ld b,a
st1:
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        ld a,(hl)
        ld (de),a
        inc hl
        inc de
        djnz st1
        ret

budget:                         ; the sprite budget, then its steadier cuts (cut_hold)
        call bud_core
        jp cut_hold

; Steadier cuts (docs/ENGINE2_PLAN.md 2.4): the street slot keeps as many of its pairs cut as it last
; needed for CUT_HOLD ticks (the least gain first, pick_pair), so that its colours do not flick from
; one picture to the next while his frames and the bullets move across its lines.
cut_hold:
        ld a,(e_m0)
        or a
        jr z,ch_none
        call ch_count
        ld hl,cut_hn
        cp (hl)
        jr c,ch_less
        ld (hl),a               ; as many as held, or more: held from now
        ld a,CUT_HOLD
        ld (cut_ht),a
        ret
ch_less:
        ld a,(cut_ht)
        or a
        jr z,ch_drop
        dec a
        ld (cut_ht),a
ch_more:
        call ch_count
        ld hl,cut_hn
        cp (hl)
        ret nc
        ld hl,e_tl
        ld a,(e_m0)
        ld b,a
        ld c,0FFh
        ld de,(en_cut)
        call pick_pair
        cp 0FFh
        ret z
        ld c,a
        call bit_of
        ld de,(en_cut)
        ld a,e
        or l
        ld e,a
        ld a,d
        or h
        ld d,a
        ld (en_cut),de
        ld hl,e_tl
        ld b,0
        add hl,bc
        add hl,bc
        ld a,(hl)
        ld ix,e_nb
        call band_dec
        jr ch_more
ch_drop:
        call ch_count
        ld (cut_hn),a
        ret
ch_none:
        xor a
        ld (cut_hn),a
        ld (cut_ht),a
        ret
ch_count:                       ; A = the cut pairs among the street slot's (en_cut's e_m0 low bits)
        ld hl,(en_cut)
        ld a,(e_m0)
        ld b,a
        ld c,0
chc1:
        srl h
        rr l
        jr nc,chc2
        inc c
chc2:
        djnz chc1
        ld a,c
        ret

bud_core:
        xor a
        ld (shot_hid),a
        ld h,a
        ld l,a
        ld (cut_mask),hl        ; (his pairs are never cut)
        ld (en_cut),hl
        ld a,(eb_cnt)
        ld b,a
        ld a,(mk_n)
        or b
        ld b,a
        ld a,(e_nb)
        or b
        ret z                   ; no enemy, no bullet, no marker: he fits beside the shots (CAP 5 + 3)
        ld a,(anchor_y)         ; his 216 rule: he moves up a line when a row of his would have y 216
        ld c,a                  ; (the enemies' are in their bands' lines)
        ld ix,r_nb
        call up_rule
        ld (r_up),a
        call bud_window
        ld a,(b_wn)             ; its counts cleared, 8 at a time (bcnt is a page of its own)
        add a,7
        ld b,32
        jr c,bu0
        rrca
        rrca
        rrca
        and 31
        ld b,a
bu0:
        ld hl,bcnt
        xor a
bu1:
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        ld (hl),a
        inc l
        djnz bu1
        ld hl,sh_tab            ; the shots on screen
        ld b,NSHOTS
bu2:
        ld a,(hl)
        call cp_hide
        jr z,bu3
        inc a
        push hl
        push bc
        ld c,1
        call add_iv
        pop bc
        pop hl
bu3:
        inc hl
        inc hl
        inc hl
        inc hl
        djnz bu2
        ld a,(mk_n)             ; the ITEM marker's rows (never cut: the others give way, below)
        or a
        jr z,bum0
        ld b,a
        ld hl,mk_rows
bum1:
        ld a,(hl)
        inc a
        push hl
        push bc
        ld c,1
        call add_iv
        pop bc
        pop hl
        inc hl
        inc hl
        inc hl
        inc hl
        djnz bum1
bum0:
        if TAGSPR
        ld a,4+VIEW_Y           ; the tag's sprites (tag_sat)
        ld c,SPR0
        call add_iv
        endif
        ld ix,r_nb              ; his bands and the enemy's
        ld a,(anchor_y)
        ld hl,r_up
        sub (hl)
        call add_bands
        ld ix,e_nb              ; (the enemies' bands carry their lines)
        xor a
        call add_bands
        ld ix,eb_tab            ; the bullets on the plane
        ld b,EB_N
bu_b1:
        push bc
        bit 0,(ix+13)
        jr z,bu_b2
        ld a,(ix+14)
        inc a
        ld c,1
        call add_iv
bu_b2:
        ld de,EB_LEN
        add ix,de
        pop bc
        djnz bu_b1
        ld a,(e_nb)             ; each of the enemy's bands: over 8 on a line, a pair goes, else a shot
        or a
        jr z,bu_f0
        ld b,a
        ld ix,e_bands
bu4:
        push bc
bu5:
        ld a,(ix+0)             ; the band's first line
        call band_max           ; A = its most on a line, HL -> that line's count
        cp 9
        jr c,bu9
        ld (b_at),hl
        ld c,(ix+0)
        call cut_pair_c         ; the enemy's pair in this band that gains least
        jr nz,bu5
        call hide_shot          ; none left there: a shot on the fullest line is left out this tick
        jr nz,bu5               ; (RoboCop never loses anything: his pairs keep their look, as approved;
bu9:                            ; no shot there either: the line keeps its ninth, a bullet's, below)
        inc ix
        inc ix
        pop bc
        djnz bu4
bu_f0:
        ld ix,eb_tab            ; each bullet on the plane: over 8 on one of its lines, an enemy pair
        ld b,EB_N               ; there goes, else a shot there, else the bullet itself this tick
bu_f1:
        push bc
        bit 0,(ix+13)
        jr z,bu_f9
bu_f2:
        ld a,(ix+14)
        inc a
        call band_max
        cp 9
        jr c,bu_f9
        ld (b_at),hl
        call band_at            ; C = the enemy's band on that line (Z: none)
        jr z,bu_f3
        call cut_pair_c
        jr nz,bu_f2
bu_f3:
        call hide_shot
        jr nz,bu_f2
        set 1,(ix+13)           ; the bullet left out this tick
        ld hl,eb_cnt
        dec (hl)
        ld a,(ix+14)
        inc a
        ld c,0FFh
        call add_iv
bu_f9:
        ld de,EB_LEN
        add ix,de
        pop bc
        djnz bu_f1
        ld a,(mk_n)             ; the ITEM marker's lines: over 8 on one, an enemy pair there goes, else
        or a                    ; a shot there (none left: the VDP leaves out the marker's row there, the
        jr z,bu_t               ; table's last)
        ld b,a
        ld ix,mk_rows
bum2:
        push bc
bum3:
        ld a,(ix+0)
        inc a
        call band_max
        cp 9
        jr c,bum9
        ld (b_at),hl
        call band_at
        jr z,bum4
        call cut_pair_c
        jr nz,bum3
bum4:
        call hide_shot
        jr nz,bum3
bum9:
        ld de,4
        add ix,de
        pop bc
        djnz bum2
bu_t:                           ; the table's 32: the tag, the shots, the enemy's rows, his and the
        ld ix,r_nb              ; bullets kept; over, the enemy's pairs go (any band, least gain first),
        call rows_sum           ; then en_rows keeps its rows within what is left (never his), and
        ld (b_rrows),a          ; eb_rows the bullets within what is left after them
        ld b,a
        ld ix,e_nb
        call rows_sum
        add a,b
        ld b,a
        ld a,(eb_cnt)
        add a,b
        ld b,a
        call sh_count
        add a,b
        ld hl,mk_n              ; (the ITEM marker's rows)
        add a,(hl)
        add a,SPR0
        cp 33
        ret c
        ld c,0FFh
        ld hl,e_tl
        ld a,(e_m)
        ld b,a
        ld de,(en_cut)
        call pick_pair
        cp 0FFh
        ret z
        ld c,a
        call bit_of
        ld de,(en_cut)
        ld a,e
        or l
        ld e,a
        ld a,d
        or h
        ld d,a
        ld (en_cut),de
        ld hl,e_tl
        ld b,0
        add hl,bc
        add hl,bc
        ld a,(hl)
        ld ix,e_nb
        call band_dec
        jr bu_t

bud_window:                     ; b_w0, b_wn: from the enemy's first band to its last + 16 lines, and
        ld a,0FFh               ; each bullet's 16 lines (239 lines at most: further lines are not
        ld (b_w0),a             ; counted; none can be in stage 1)
        xor a
        ld (b_wn),a             ; (its end, until the count)
        ld a,(e_nb)             ; the enemies' bands
        or a
        jr z,bw1
        ld b,a
        ld hl,e_bands
bw0:
        ld a,(hl)
        ld de,b_w0
        ex de,hl
        cp (hl)
        jr nc,bwa
        ld (hl),a
bwa:
        add a,16
        ld hl,b_wn
        cp (hl)
        jr c,bwb
        ld (hl),a
bwb:
        ex de,hl
        inc hl
        inc hl
        djnz bw0
bw1:
        ld ix,eb_tab
        ld b,EB_N
        ld de,EB_LEN
bw2:
        bit 0,(ix+13)
        jr z,bw4
        ld a,(ix+14)
        inc a
        ld hl,b_w0
        cp (hl)
        jr nc,bw3
        ld (hl),a
bw3:
        add a,16
        ld hl,b_wn
        cp (hl)
        jr c,bw4
        ld (hl),a
bw4:
        add ix,de
        djnz bw2
        ld a,(mk_n)             ; the ITEM marker's rows' 16 lines
        or a
        jr z,bw6
        ld b,a
        ld ix,mk_rows
bwm1:
        ld a,(ix+0)
        inc a
        ld hl,b_w0
        cp (hl)
        jr nc,bwm2
        ld (hl),a
bwm2:
        add a,16
        ld hl,b_wn
        cp (hl)
        jr c,bwm3
        ld (hl),a
bwm3:
        ld de,4
        add ix,de
        djnz bwm1
bw6:
        ld a,(b_w0)
        ld b,a
        ld a,(b_wn)
        sub b
        cp 240
        jr c,bw5
        ld a,239
bw5:
        ld (b_wn),a
        ret

cut_pair_c:                     ; C = an enemy band's first line: its uncut pair that gains least goes to
        ld hl,e_tl              ; its one-layer version (en_cut; the band a row less, on its lines too):
        ld a,(e_m)              ; NZ when there was one
        ld b,a
        ld de,(en_cut)
        call pick_pair
        cp 0FFh
        ret z
        call bit_of
        ld de,(en_cut)
        ld a,e
        or l
        ld e,a
        ld a,d
        or h
        ld d,a
        ld (en_cut),de
        push ix
        ld ix,e_nb
        ld a,c
        call band_dec
        pop ix
        ld a,c
        ld c,0FFh
        call add_iv
        or 1
        ret

hide_shot:                      ; b_at -> the fullest line's count: a shot on that line is left out this
        ld a,(b_at)             ; tick (its row under the display, shot_hid; one less on its lines): NZ
        ld hl,b_w0              ; when there was one (bcnt is a page: b_at's low byte is the index)
        add a,(hl)
        ld e,a                  ; that line
        ld hl,sh_tab
        ld bc,NSHOTS*256+1      ; C = the shot's bit
hs1:
        ld a,(hl)
        call cp_hide
        jr z,hs2
        ld d,a
        ld a,e
        sub d
        dec a                   ; the line - (y + 1)
        cp 16
        jr c,hs3
hs2:
        inc hl
        inc hl
        inc hl
        inc hl
        sla c
        djnz hs1
        xor a
        ret
hs3:
        ld a,(hide_y)
        ld (hl),a               ; under the display this tick
        ld a,(shot_hid)
        or c
        ld (shot_hid),a
        ld a,d
        inc a
        ld c,0FFh
        call add_iv
        or 1
        ret

band_at:                        ; b_at -> a line's count: C = the first line of the enemies' band holding the
        ld a,(e_nb)             ; line, NZ; Z when none does
        or a
        ret z
        ld b,a
        ld a,(b_at)
        ld hl,b_w0
        add a,(hl)
        ld d,a                  ; the line
        ld e,0                  ; (the bands carry their lines)
        ld hl,e_bands
ba1:
        ld a,e
        add a,(hl)
        ld c,a                  ; the band's first line
        ld a,d
        sub c
        cp 16
        jr c,ba2
        inc hl
        inc hl
        djnz ba1
        xor a
        ret
ba2:
        ld c,(hl)
        or 1
        ret

up_rule:                        ; C = the anchor's line, IX -> bands: A = 1 when a band's rows would
        ld a,(ix+0)             ; have y 216, else 0
        or a
        ret z
        ld b,a
        push ix
ur1:
        ld a,c
        add a,(ix+1)
        dec a
        cp 216
        jr z,ur2
        inc ix
        inc ix
        djnz ur1
        pop ix
        xor a
        ret
ur2:
        pop ix
        ld a,1
        ret

band_dec:                       ; IX -> bands, A = a band's dy: that band has a row less
        push bc
        push ix
        ld b,(ix+0)
bd1:
        cp (ix+1)
        jr z,bd2
        inc ix
        inc ix
        djnz bd1
        jr bd3
bd2:
        dec (ix+2)
bd3:
        pop ix
        pop bc
        ret

rows_sum:                       ; IX -> bands: A = their rows
        ld a,(ix+0)
        or a
        ret z
        push bc
        ld b,a
        xor a
        push ix
rsu1:
        add a,(ix+2)
        inc ix
        inc ix
        djnz rsu1
        pop ix
        pop bc
        ret

add_bands:                      ; IX -> bands, A = their base line (the anchor's, less the 216 rule's):
        ld d,a                  ; each band's rows on its 16 lines
        ld a,(ix+0)
        or a
        ret z
        ld b,a
        push ix
ab1:
        push bc
        push de
        ld a,d
        add a,(ix+1)
        ld c,(ix+2)
        call add_iv
        pop de
        pop bc
        inc ix
        inc ix
        djnz ab1
        pop ix
        ret

addl:   macro                   ; one line's count + C (add_iv's unrolled block)
        ld a,(hl)
        add a,c
        ld (hl),a
        inc l
        endm

add_iv:                         ; A = a first line, C = sprites (FFh: one less): on its 16 lines within
        ld hl,b_w0              ; the window
        sub (hl)                ; d = the line - the window's first (mod 256)
        ld hl,b_wn
        ld b,(hl)
        cp b
        jr c,aiv1
        add a,16                ; d + 16 over 256: it starts above the window, d + 16 - 256 lines in
        ret nc
        ret z
        cp b
        jr c,aiv0
        ld a,b
aiv0:
        ld b,a
        ld hl,bcnt
        jr aiv3
aiv1:
        ld l,a                  ; HL -> bcnt + d (bcnt is page-aligned)
        ld h,bcnt>>8
        ld a,b
        sub l                   ; the window's lines from d on
        cp 16
        jr c,aiv2
        ld a,16
aiv2:
        ld b,a
aiv3:                           ; B lines (1-16) from HL: + C each, into the unrolled block B steps
        ld a,b                  ; before its end
        add a,a
        add a,a
        ld e,a
        ld d,0
        push hl
        ld hl,aiv_end
        or a
        sbc hl,de
        ex (sp),hl
        ret
aiv_blk:
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
        addl
aiv_end:
        ret

bmq:    macro                   ; band_max's quick look at a line: on to bm_full at 9 or more
        ld a,(hl)
        cp 9
        jr nc,bm_full
        inc l
        endm

band_max:                       ; A = a first line: A = the most sprites on its 16 lines (within the
        ld hl,b_w0              ; window), HL -> that line's count; under 9 everywhere: A = 0 (none to
        sub (hl)                ; cut, the caller's test only)
        ld l,a
        ld h,bcnt>>8
        ld a,(b_wn)
        sub l
        jp c,bm9
        jp z,bm9
        cp 16
        jr c,bm_full0           ; (cut by the window's end: the full scan)
        push hl
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        bmq
        pop hl
        xor a
        ret
bm_full:
        pop hl
        ld a,16
bm_full0:
        cp 16
        jr c,bm0
        ld a,16
bm0:
        ld b,a
        ld c,0
        ld e,l
bm1:
        ld a,(hl)
        cp c
        jr nc,bm3
bm2:
        inc l
        djnz bm1
        ld l,e
        ld a,c
        ret
bm3:
        ld c,a
        ld e,l
        jr bm2
bm9:
        xor a                   ; (outside the window: none)
        ret

pick_pair:                      ; HL -> (band line, rank) pairs, B = their count, C = a band's line (FFh:
        ld a,0FFh               ; any; no band starts there), DE = the cut mask: A = the uncut pair there
        ld (pp_t),a             ; whose rank (gain) is least, FFh none
        ld (pp_rank),a
        ld a,b
        or a
        jr z,pp9
        xor a
        ld (pp_i),a
        push ix
        ld ix,1                 ; the pair's bit
pp1:
        ld a,c
        cp 0FFh
        jr z,pp2
        cp (hl)
        jr nz,pp4
pp2:
        push ix                 ; cut already?
        ex (sp),hl
        ld a,l
        and e
        jr nz,pp3
        ld a,h
        and d
pp3:
        pop hl
        jr nz,pp4
        inc hl
        ld a,(hl)
        dec hl
        push hl
        ld hl,pp_rank
        cp (hl)
        jr nc,pp35
        ld (hl),a
        ld a,(pp_i)
        ld (pp_t),a
pp35:
        pop hl
pp4:
        inc hl
        inc hl
        add ix,ix
        ld a,(pp_i)
        inc a
        ld (pp_i),a
        djnz pp1
        pop ix
pp9:
        ld a,(pp_t)
        ret

bit_of:                         ; A = t (0-15): HL = 1 << t (A kept)
        ld hl,1
        or a
        ret z
        push bc
        ld b,a
bo1:
        add hl,hl
        djnz bo1
        pop bc
        ret

en_prep:                        ; the working slot's sprites this tick, in its draw block: its picture
        call db_ptr             ; (en_rec), its anchor's line and its 216 rule, its bands (first line,
        ld (iy+DR_ON),0          ; rows) appended to e_nb and its pairs (their band's line, rank) to e_tl,
        ld a,(en_on)            ; its first pair there (DR_PB); its anchor's x waits for the plane's left
        or a                    ; (bud_scan)
        jr nz,epf0
        ld (iy+DR_FLASH),a      ; (an empty slot: no flash carried to its next enemy)
        ret
epf0:
        ld a,(en_flash)         ; (P7: a hit's flash in any of the picture's ticks, ORed: msx/far2.asm
        or (iy+DR_FLASH)        ; x_cad_set clears it at the burst's start)
        ld (iy+DR_FLASH),a
        ld a,(en_hid)           ; (hidden: not drawn this tick)
        or a
        ret nz
        call en_rec             ; B = n, HL -> m
        ld a,b
        or a
        ret z
        ld (iy+DR_N),a
        ld a,(hl)
        ld (iy+DR_M),a
        inc hl
        ld (iy+DR_MAIN),l
        ld (iy+DR_MAIN+1),h
        push hl
        call tail_of
        ld (iy+DR_TAIL),l
        ld (iy+DR_TAIL+1),h
        pop hl
        ld ix,tb_nb             ; its bands (dy, rows)
        push iy
        call scan_bands         ; (it takes IY)
        pop iy
        ld a,(en_y)
        ld (iy+DR_AY),a
        ld c,a
        ld ix,tb_nb
        call up_rule
        ld (iy+DR_UP),a
        ld a,(st_flags)         ; (the vertical maps: the rows' 16-bit screen lines' base, DR_SY)
        rrca
        jr nc,epr0
        ld hl,(en_y)
        ld de,(v_eby)
        or a
        sbc hl,de
        ld e,(iy+DR_UP)
        ld d,0
        sbc hl,de
        ld de,8
        add hl,de
        ld (iy+DR_SY),l
        ld (iy+DR_SY+1),h
epr0:
        ld a,(iy+DR_AY)
        sub (iy+DR_UP)
        ld c,a                  ; its bands' base line
        ld a,(tb_nb)
        or a
        jr z,epr2
        ld b,a
        ld a,(e_nb)
        ld e,a
        add a,b
        ld (e_nb),a
        ld d,0
        ld hl,e_bands
        add hl,de
        add hl,de
        ex de,hl
        ld hl,tb_nb+1
epr1:
        ld a,(hl)
        add a,c
        ld (de),a               ; the band's first line
        inc hl
        inc de
        ld a,(hl)
        ld (de),a               ; its rows
        inc hl
        inc de
        djnz epr1
epr2:
        ld a,(e_m)              ; its pairs: the tail's entries (bank, offset, band dy, rank)
        ld (iy+DR_PB),a
        ld a,(iy+DR_M)
        or a
        jr z,epr4
        ld b,a
        ld a,(e_m)
        ld e,a
        add a,b
        ld (e_m),a
        ld d,0
        ld hl,e_tl
        add hl,de
        add hl,de
        ex de,hl
        ld l,(iy+DR_TAIL)
        ld h,(iy+DR_TAIL+1)
epr3:
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        add a,c
        ld (de),a               ; its band's first line
        inc hl
        inc de
        ld a,(hl)
        ld (de),a               ; its rank
        inc hl
        inc de
        djnz epr3
epr4:
        ld (iy+DR_ON),1
        ret

en_rows:                        ; IY -> a slot's draw block, DE -> its first row: its rows (DR_NROWS; n_en
        ld (iy+DR_NROWS),0       ; counts both slots'), en_cut's pairs as their one-layer versions (in
        ld a,(n_en)             ; their A's pattern slot), within b_room; DE -> after them
        add a,SPR0
        ld (iy+DR_PLACE),a       ; (its first attribute: after the rows before it)
        ld a,(iy+DR_ON)
        or a
        ret z
        ld a,(iy+DR_BANK)
        call map8
        ld l,(iy+DR_MAIN)
        ld h,(iy+DR_MAIN+1)
        push hl
        pop ix
        xor a
        ld (en_last),a
        push iy
        pop hl
        ld bc,DR_RSRC
        add hl,bc
        ld (rs_ptr),hl
        push de
        call cut_local          ; its own pairs' cut bits (bit t), shifted out at each pair's A
        pop de
        ld (enu_cutv),a
        ld a,(iy+DR_AY)         ; its rows' y: the anchor's line - the 216 rule - 1 + dy
        sub (iy+DR_UP)
        dec a
        ld (ey_base),a
        ld a,(iy+DR_N)
        ld b,a
        ld c,0                  ; the entry's index: its pattern slot
enr1:
        push bc
        ld a,(ix+5)             ; its link
        cp 040h
        jr nz,enr2
        ld a,(en_last)          ; a pair's B: left out with its pair cut
        or a
        jp nz,enr_skip
        jr enr_own
enr2:
        bit 7,a
        jr z,enr_own            ; a box of one layer
        and 07Fh
        ld b,a                  ; t
        ld hl,enu_cutv          ; (the pairs come in order: t's bit is bit 0 now)
        srl (hl)
        sbc a,a
        ld (en_last),a          ; (nonzero: cut)
        jr z,enr_own
        push de                 ; its one-layer version: the tail's t
        ld l,b
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de               ; 5 t
        ld e,(iy+DR_TAIL)
        ld d,(iy+DR_TAIL+1)
        add hl,de
        ld de,(rs_ptr)
        ld bc,3
        ldir
        pop de
        jr enr_emit
enr_own:
        push de
        push ix
        pop hl
        inc hl
        inc hl
        ld de,(rs_ptr)
        ld bc,3
        ldir
        pop de
enr_emit:
        pop bc
        push bc
        ld a,c                  ; its pattern: the entry's own slot
        add a,(iy+DR_SLOT)
        add a,a
        add a,a
        ld (rs_pat),a
        ld a,(n_en)
        ld hl,b_room
        cp (hl)
        jr nc,enr_skip
        ld a,(st_flags)         ; (the vertical maps: a row off the play field's lines hidden, F4)
        rrca
        jr nc,enr_y
        ld a,(ix+0)
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld c,(iy+DR_SY)
        ld b,(iy+DR_SY+1)
        add hl,bc
        ld b,0                  ; (no EC bit)
        ld a,h
        or a
        jr nz,enr_hide
        ld a,l
        cp PLAY_H+15
        jr nc,enr_hide
enr_y:
        ld a,(ey_base)
        add a,(ix+0)
        ld (de),a               ; y
        ld a,(ix+1)             ; dx
        bit 7,(iy+DR_PIC+1)     ; (DR_MIR: the mirrored box's left, -dx - 14: x to 1 - x about the
        jr z,enr_dx             ; anchor, a box 16 px wide; docs/F5_DESIGN.md 2.1)
        cpl
        sub 13
enr_dx:
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld c,(iy+DR_AX)
        ld b,(iy+DR_AX+1)
        add hl,bc               ; x, 16 bits
        ld b,0
        ld a,h
        or a
        jr z,enr_x
        inc a
        jr nz,enr_hide
        ld a,l
        cp 0E0h
        jr c,enr_hide
        add a,32
        ld l,a
        ld b,080h               ; -32..-1: EC
        jr enr_x
enr_hide:
        ld a,(hide_y)
        ld (de),a
        ld l,0
enr_x:
        push hl
        ld hl,(rs_ptr)
        inc hl
        inc hl
        inc hl
        ld (hl),b               ; its EC bit
        inc hl
        ld (rs_ptr),hl
        pop hl
        inc de
        ld a,l
        ld (de),a               ; x
        inc de
        ld a,(rs_pat)
        ld (de),a               ; pattern
        inc de
        xor a
        ld (de),a
        inc de
        inc (iy+DR_NROWS)
        ld hl,n_en
        inc (hl)
enr_skip:
        ld bc,6
        add ix,bc
        pop bc
        inc c
        dec b
        jp nz,enr1
        ret

en_upload:                      ; IY -> a slot's draw block, E = the set: its patterns when its picture is
        ld a,e                  ; new to the set (its main entries from DR_SLOT), its pairs' A slots as
        ld (up_set),a           ; this tick's cuts want them (A or its one-layer version), its colour rows
        ld a,(iy+DR_NROWS)       ; when they differ (place, count | flash, rows); with no rows of its,
        or a                    ; others' rows take its place: the set's copy of its rows is gone
        jr nz,enu0
        call enu_rows
        ld (hl),0FFh
        ret
enu0:
        push iy
        pop hl
        ld bc,DR_SETPIC
        add hl,bc
        ld d,0
        add hl,de
        add hl,de               ; -> DR_SETPIC + 2 x the set: the picture its slots hold, a word
        ld c,(iy+DR_PIC)        ; with DR_MIR (the same picture turned the other way is new to the
        ld b,(iy+DR_PIC+1)      ; set: its patterns are uploaded again)
        ld a,(hl)
        inc hl
        cp c
        jr nz,enu1
        ld a,(hl)
        cp b
        jr z,enu_cut
enu1:
        ld (hl),b
        dec hl
        ld (hl),c
        if DR_SETCUT-DR_SETPIC-4
        error "msx/budget.asm enu0: DR_SETCUT is not DR_SETPIC + 4"
        endif
        inc hl
        inc hl
        inc hl
        inc hl                  ; DR_SETPIC + 4 + 2 x the set,
        or a
        sbc hl,de               ; - the set: DR_SETCUT + the set
        ld (hl),0               ; (the main entries, no cuts)
        ld a,(iy+DR_SLOT)
        call enu_vram
        ld a,(iy+DR_BANK)
        call map8
        ld l,(iy+DR_MAIN)
        ld h,(iy+DR_MAIN+1)
        ld a,(iy+DR_N)
        ld b,a
enu2:
        call pump
        push bc
        push hl
        inc hl
        inc hl
        call pool_src_e
        call enu_pat
        pop hl
        ld bc,6
        add hl,bc
        pop bc
        djnz enu2
enu_cut:                        ; its pairs whose cut differs from what the set's slots hold: their A's
        call cut_local          ; slot gets A or its one-layer version
        ld (enu_cutv),a
        ld c,a
        push iy
        pop hl
        ld de,DR_SETCUT
        add hl,de
        ld a,(up_set)
        ld e,a
        ld d,0
        add hl,de
        ld a,(hl)
        xor c
        jp z,enu_col
        ld (hl),c
        ld (enu_chg),a
        ld a,(iy+DR_BANK)
        call map8
        ld l,(iy+DR_MAIN)
        ld h,(iy+DR_MAIN+1)
        push hl
        pop ix
        ld a,(iy+DR_N)
        ld b,a
        ld c,0                  ; the entry's index
enuc3:
        push bc
        ld a,(ix+5)
        bit 7,a
        jr z,enuc5              ; not a pair's A
        and 07Fh
        ld b,a                  ; t
        call bit_of
        ld a,(enu_chg)
        and l
        jr z,enuc5
        ld a,(iy+DR_SLOT)
        add a,c
        call enu_vram
        ld a,(enu_cutv)
        and l
        jr z,enuc4
        ld l,b                  ; cut: the tail's t
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,de
        ld e,(iy+DR_TAIL)
        ld d,(iy+DR_TAIL+1)
        add hl,de
        jr enuc4a
enuc4:
        push ix                 ; not cut: the entry itself
        pop hl
        inc hl
        inc hl
enuc4a:
        call pool_src_e
        call enu_pat
        ld a,(iy+DR_BANK)        ; (pool_src_e maps the pool at A000h; the record stays at 8000h)
        call map8
enuc5:
        ld bc,6
        add ix,bc
        pop bc
        inc c
        djnz enuc3
enu_col:
        call enu_rows           ; HL -> the set's copy of its rows
        push hl
        ld a,(iy+DR_PLACE)
        cp (hl)
        jr nz,enc_new
        inc hl
        call en_place
        cp (hl)
        jr nz,enc_new
        and 07Fh
        add a,a
        add a,a
        ld b,a
        inc hl
        push iy
        pop de
        push hl
        ld hl,DR_RSRC
        add hl,de
        ex de,hl
        pop hl
enc1:
        ld a,(de)
        cp (hl)
        jr nz,enc_new
        inc de
        inc hl
        djnz enc1
        pop hl
        ret
enc_new:
        pop hl                  ; the set's copy of the rows, then the colours
        ld a,(iy+DR_PLACE)
        ld (hl),a
        inc hl
        call en_place
        ld (hl),a
        inc hl
        and 07Fh
        add a,a
        add a,a
        ld c,a
        ld b,0
        ex de,hl
        push iy
        pop hl
        push bc
        ld bc,DR_RSRC
        add hl,bc
        pop bc
        ldir
        ld a,(iy+DR_PLACE)       ; its colour rows from its place
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(up_set)
        or a
        ld bc,02C00h            ; 1EC00h on
        jr z,enc3
        ld bc,02800h
enc3:
        add hl,bc
        ld a,7
        call vram_ati
        ld a,(iy+DR_NROWS)
        ld b,a
        push iy
        pop hl
        ld de,DR_RSRC
        add hl,de
enc4:
        push bc
        push hl
        call pool_src_e
        ld a,(hl)               ; its EC bit
        ex de,hl
        ld bc,32
        add hl,bc
        ld c,a
        ld a,(iy+DR_FLASH)       ; a hit's flash: every line FLASH_COL (CC kept)
        or a
        jr z,enc4b
        ld a,c
        or FLASH_COL
        ld c,a
        ld b,16
enc4a:
        ld a,(hl)
        and 040h
        or c
        out (VDP_DATA),a
        inc hl
        djnz enc4a
        jr enc7
enc4b:
        ld a,c
        or a
        jr nz,enc5
        ld c,VDP_DATA
        call outi16
        jr enc7
enc5:
        ld b,16
enc6:
        ld a,(hl)
        or c
        out (VDP_DATA),a
        inc hl
        djnz enc6
enc7:
        pop hl
        ld bc,4
        add hl,bc
        pop bc
        djnz enc4
        ret

enu_rows:                       ; HL -> the set's copy of the slot's colour rows (DR_ROWS + set x E_SET_ROWS)
        push iy
        pop hl
        ld de,DR_ROWS
        add hl,de
        ld a,(up_set)
        or a
        ret z
        ld de,E_SET_ROWS
        add hl,de
        ret

enu_pat:                        ; DE -> a pattern's 32 bytes at A000h (pool_src_e), VRAM's address set:
        bit 7,(iy+DR_PIC+1)     ; to the VDP, mirrored with DR_MIR (outm32 in the maps 2-7 overlay: only
        jp nz,outm32            ; maps 2-7 set DR_MIR, so map 1, whose words fill MAPRAM, never calls it)
        ex de,hl
        ld c,VDP_DATA
        jp outi32

enu_vram:                       ; A = a pattern slot: VRAM at it in up_set's pattern table
        push hl
        push bc
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; 32 slot
        ld a,(up_set)
        or a
        ld bc,03000h            ; 1F000h
        jr z,env1
        ld bc,02000h            ; 1E000h
env1:
        add hl,bc
        ld a,7
        call vram_ati
        pop bc
        pop hl
        ret

cut_local:                      ; IY -> a slot's draw block: A = its own pairs' cut bits (bit t: its pair t)
        ld de,(en_cut)
        ld a,(iy+DR_PB)
        or a
        jr z,cul2
        ld b,a
cul1:
        srl d
        rr e
        djnz cul1
cul2:
        ld a,(iy+DR_M)
        call mask_of
        and e
        ret

mask_of:                        ; A = m (0-8): A = its m low bits
        or a
        ret z
        ld b,a
        xor a
mo1:
        scf
        rla
        djnz mo1
        ret

en_place:                       ; IY -> a slot's draw block: A = its rows' count | 80h during a hit's flash
        ld a,(iy+DR_FLASH)
        or a
        ld a,(iy+DR_NROWS)
        ret z
        or 080h
        ret

pool_src_e:                     ; as pool_src, for the enemies' pool (blob ENE, or EN2: ene_b)
        ld a,(ene_b)
        add a,(hl)
        call mapa
        inc hl
        ld e,(hl)
        inc hl
        ld a,(hl)
        add a,0A0h
        ld d,a
        inc hl
        ret

