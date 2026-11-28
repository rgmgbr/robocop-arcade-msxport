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


; --- the sprite budget (M3 step d; characters first since cf2, docs/CHARACTERS_FIRST.md). The VDP shows 8
; sprites on a line and drops the later ones in the table. The table, front to back: an explosion's slot,
; his shots and the enemies' bullets that have room on all their 16 lines (tier 1), RoboCop, the enemies
; (the slot up high, the street's), the shots and bullets with room for their pixels' lines only (tier 2),
; the ITEM marker; a shot or bullet with no room for its pixels is not a sprite that tick (tier 3). RoboCop
; never loses anything, the enemies lose a pair only where the characters themselves pass 8 on a line
; (both slots beside him) and for the table's 32 (msx/bud_far.asm; until cf1 a shot, a bullet or the
; marker cut the enemies' pairs: 11-78 % of the ticks with an enemy, maps 1-5).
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
        ld a,b                  ; at most; SPD6: a band's rows from B, the entries left, at its start
        or a                    ; and at the next band's start, 23 T-states an entry spared; IY kept)
        ret z
        push ix
        pop de
        ld c,080h               ; (no band yet: no dy is -128)
sb1:
        ld a,(hl)
        cp c
        jr z,sb2
        ld c,a                  ; a new band: its dy, and the entries left from it on
        inc (ix+0)
        inc de
        ld (de),a
        inc de
        ld a,b
        ld (de),a
sb2:
        ld a,l
        add a,6
        ld l,a
        jr nc,sb3
        inc h
sb3:
        djnz sb1
        ld a,(ix+0)             ; each band's rows: its entries left less the next band's (the last
        cp 2                    ; band's: its own, B ending at 0)
        ret c
        dec a
        ld b,a
        ex de,hl
        ld c,(hl)
sb4:
        dec hl
        dec hl
        ld a,(hl)
        ld e,a
        sub c
        ld (hl),a
        ld c,e
        djnz sb4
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

bud_core:                       ; (cf2: characters first) the lines and the projectiles' tiers, the table's
        ld a,FAR18_BANK          ; 32: msx/bud_far.asm x_bud, FAR4 at A000h (robo_sprites has put the
        call mapa               ; characters' rows in sat_buf)
        jp bud18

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
        call scan_bands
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
        ld hl,n_en              ; their A's pattern slot), within b_room; DE -> after them
        ld a,(hl)
        add a,SPR0
        ld (iy+DR_PLACE),a       ; (its first attribute: after the rows before it)
        ld a,(iy+DR_ON)
        or a
        ret z
        ld a,(iy+DR_BANK)
        call map8
        xor a
        ld (en_last),a
        push de
        call cut_local          ; its own pairs' cut bits (bit t), shifted out at each pair's A
        ld e,a                  ; (F7s2: the loop's state in registers; no routine run by an interrupt
        ld a,(b_room)           ; uses the second set, EXX. Second set: B the entries left, C the
        sub (hl)                ; entry's pattern, D the rows b_room still takes (b_room - n_en: n_en
        ld d,a                  ; is never over it; HL kept by map8 and cut_local), E the cut bits, HL
                                ; -> its next row's source. First set: IX -> the entry, HL -> the row,
                                ; BC = the anchor's x, DE free)
        push iy
        pop hl
        ld bc,DR_RSRC
        add hl,bc
        ld a,(iy+DR_SLOT)
        add a,a
        add a,a
        ld c,a
        ld b,(iy+DR_N)
        exx
        pop hl
        ld a,(iy+DR_AY)         ; its rows' y: the anchor's line - the 216 rule - 1 + dy
        sub (iy+DR_UP)
        dec a
        ld (ey_base),a
        ld c,(iy+DR_AX)
        ld b,(iy+DR_AX+1)
        ld e,(iy+DR_MAIN)
        ld d,(iy+DR_MAIN+1)
        push de
        pop ix
        jr enr1
enr_a:
        ld e,a                  ; (2t)
        exx
        srl e                   ; (the pairs come in order: t's bit is bit 0 now)
        exx
        sbc a,a
        ld (en_last),a          ; (nonzero: cut)
        jr z,enr_own
        ld d,0                  ; its one-layer version: the tail's t, 5 bytes each
        push hl
        ld l,(iy+DR_TAIL)
        ld h,(iy+DR_TAIL+1)
        add hl,de
        add hl,de
        srl e
        add hl,de
        exx                     ; (its 3 bytes to the second set's HL; BC, the anchor's x, as it was)
        push hl
        exx
        pop de
        push bc
        ldi
        ldi
        ldi
        pop bc
        pop hl
        push de
        exx
        pop hl
        jr enr_emit
enr1:
        ld a,(ix+5)             ; its link
        cp 040h
        jr z,enr_b              ; a pair's B
        add a,a
        jr c,enr_a              ; a pair's A (A = t x 2); else a box of one layer
enr_own:
        exx
        ld a,(ix+2)             ; its source, 3 bytes
        ld (hl),a
        inc hl
        ld a,(ix+3)
        ld (hl),a
        inc hl
        ld a,(ix+4)
        ld (hl),a
        inc hl
enr_emit:                       ; (second set) within b_room
        dec d
        jp m,enr_hid
        ld a,(st_flags)         ; (the vertical maps: a row off the play field's lines hidden, F4)
        rrca
        jr c,enr_v
        exx
enr_y:
        ld a,(ey_base)
        add a,(ix+0)
        ld (hl),a               ; y
        ld a,(ix+1)             ; dx
        bit 7,(iy+DR_PIC+1)     ; (DR_MIR: the mirrored box's left, -dx - 14: x to 1 - x about the
        jr z,enr_dx             ; anchor, a box 16 px wide; docs/F5_DESIGN.md 2.1)
        cpl
        sub 13
enr_dx:
        ld e,a
        rla
        sbc a,a
        ld d,a
        ex de,hl
        add hl,bc               ; x, 16 bits
        ex de,hl
        ld a,d
        or a
        jr nz,enr_ec
        exx
        ld (hl),a               ; its EC bit: none
enr_put:                        ; (second set) the row
        inc hl
        ld a,c
        exx
        inc hl
        ld (hl),e               ; x
        inc hl
        ld (hl),a               ; pattern
        inc hl
        ld (hl),0
        inc hl
enr_next:
        ld de,6
        add ix,de
        exx
        ld a,c
        add a,4
        ld c,a
        dec b
        exx
        jp nz,enr1
        ex de,hl                ; n_en: b_room less the rows it could still take; its rows: those
        ld hl,n_en              ; made
        ld a,(b_room)
        exx
        sub d
        exx
        ld c,a
        sub (hl)
        ld (iy+DR_NROWS),a
        ld (hl),c
        ret
enr_b:
        ld a,(en_last)          ; a pair's B: left out with its pair cut
        or a
        jr z,enr_own
        jr enr_next
enr_v:                          ; (second set)
        exx
        ld a,(ix+0)
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld a,(iy+DR_SY)
        add a,e
        ld e,a
        ld a,(iy+DR_SY+1)
        adc a,d
        jr nz,enr_xh
        ld a,e
        cp PLAY_H+15
        jr c,enr_y
        jr enr_xh
enr_ec:                         ; x -256..-1: an entry with EC from L 100h - st_ecut on (F7g3; maps 1-2:
        inc a                   ; -32..-1; maps 3-7: -15..-1, a box at -16 or less wholly left of the
        jr nz,enr_xh            ; plane takes none of its lines' 8: msx/gameinit_far.asm stage_set)
        ld a,(st_ecut)
        add a,e
        jr nc,enr_xh
        ld a,e
        add a,32
        ld e,a
        exx
        ld (hl),080h            ; EC
        jr enr_put
enr_xh:                         ; (off the plane or the play field's lines: no row, so no entry of the
        exx                     ; table and no line of the budget's: cf2; its y written, as before)
enr_hid:                        ; (second set) the row not taken: b_room's count and its source back
        inc d
        dec hl
        dec hl
        dec hl
        exx
        jr enr_next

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
        ld a,(pmp_fd)           ; (FIX28) a job's step in the pump (a tile load moved the address: e_m3_133.4,
        or a                    ; slot 1's last six patterns written into the tile cache) set it again
        call nz,enu_va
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
        call sw_hgrp            ; (cf4b: a split's rows each at its place, sw_hrow)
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
        call sw_hrow            ; (C: not in this pass's table, cf4c)
        push bc
        push hl
        jr c,enc7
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

enu_va:                         ; (FIX28) B = the main entries left: VRAM at this entry's slot again, pmp_fd cleared
        xor a
        ld (pmp_fd),a
        ld a,(iy+DR_N)
        sub b
        add a,(iy+DR_SLOT)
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

