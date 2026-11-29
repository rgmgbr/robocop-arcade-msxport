; msx/enrows_far.asm (included by msx/far18.asm; PERF1 SPR, 2026-11-29): the enemies' rows (robo_sprites'
; en_emit, msx/robosprites.asm), out of the fixed code. x_en_rows is msx/budget.asm's en_rows as it was (the generic
; path), with fast loops for its common case: no pair of the slot cut (its cut bits 0: every A and B is a row of its
; own), the room for every entry (no row given way for b_room) and the anchor's x 0-255. They stream the record with
; HL and copy each entry's source with LDIs, the vertical maps' and the mirror's tests made once a call: the same
; rows, sources, counts and registers as the generic path. It reads its record at 8000h (map8); FAR18 at A000h.
; Nothing here maps A000h nor reads B800h-BFFFh (the MSX Pico+ rule).
x_en_emit:                      ; the enemies' rows after his in sat_buf (n_en; the slot up high's first),
        xor a                   ; en_cut's pairs as their one-layer versions, within b_room
        ld (n_en),a
        ld a,(n_robo)
        add a,a
        add a,a
        ld e,a
        ld d,sat_buf/256
        ld iy,db_blk+DB_LEN
        call x_en_rows
        ld iy,db_blk
        jp x_en_rows

x_en_rows:                      ; IY -> a slot's draw block, DE -> its first row: its rows (DR_NROWS; n_en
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
        ld a,e                  ; (PERF1) the fast loops when no pair of its is cut, the room holds every
        or (iy+DR_AX+1)         ; entry and the anchor's x is 0-255: the same rows, sources and counts
        jr nz,enr_gen
        bit 7,d
        jr nz,enr_gen
        ld a,(iy+DR_N)
        dec a
        cp d                    ; (N - 1 < D: N <= D; N = 0 gives FFh: the loop as before)
        jp c,enr_fast
enr_gen:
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

; --- (PERF1) the fast loops. Second set: B the entries left, C the entry's pattern, D ey_base, E the anchor's x,
; HL -> the row. First set: HL -> the entry (y, dx, its source's 3 bytes, its link), DE -> its row's source, BC
; spent by the LDIs. IX -> the loop's next step (the shared paths return through it).
enr_fast:                       ; (first set; the stack: the first row)
        ld a,(iy+DR_AY)         ; its rows' y: the anchor's line - the 216 rule - 1 + dy
        sub (iy+DR_UP)
        dec a
        ld (ey_base),a
        exx
        pop hl
        push hl
        ld d,a
        ld e,(iy+DR_AX)
        ld a,(iy+DR_SLOT)
        add a,a
        add a,a
        ld c,a
        ld b,(iy+DR_N)
        exx
        push iy
        pop hl
        ld de,DR_RSRC
        add hl,de
        ex de,hl
        ld l,(iy+DR_MAIN)
        ld h,(iy+DR_MAIN+1)
        ld a,(st_flags)         ; (the vertical maps: a row off the play field's lines hidden, F4)
        rrca
        jr c,enf_v
        ld ix,enf_hn_nx
        bit 7,(iy+DR_PIC+1)     ; (DR_MIR: dx to -dx - 14, as cpl and sub 13)
        exx
        jr z,enf_hn
        ld ix,enf_hm_nx
        jp enf_hm
enf_v:
        ld ix,enf_vn_nx
        bit 7,(iy+DR_PIC+1)
        exx
        jr z,enf_vn
        ld ix,enf_vm_nx
        jp enf_vm

enf_hn:                         ; (second set) the next entry
        exx
        ld a,(hl)               ; y
        inc hl
        exx
        add a,d
        ld (hl),a               ; the row's y
        exx
        ld a,(hl)               ; dx
        inc hl
        ldi                     ; its source
        ldi
        ldi
        inc hl                  ; (its link)
        exx
        or a
        jp m,enf_hn_n
        add a,e                 ; x
        jp c,enf_off
enf_hn_p:                       ; A = x (0-255): the row
        inc hl
        ld (hl),a
        inc hl
        ld (hl),c
        inc hl
        ld (hl),0
        inc hl
        exx
        xor a
        ld (de),a               ; its EC bit: none
        inc de
        exx
enf_hn_nx:
        ld a,c
        add a,4
        ld c,a
        djnz enf_hn
        jp enf_end
enf_hn_n:
        add a,e
        jr c,enf_hn_p
        jp enf_ec

enf_hm:                         ; (second set) the same, mirrored
        exx
        ld a,(hl)
        inc hl
        exx
        add a,d
        ld (hl),a
        exx
        ld a,(hl)
        inc hl
        ldi
        ldi
        ldi
        inc hl
        exx
        cpl
        sub 13
        jp m,enf_hm_n
        add a,e
        jp c,enf_off
enf_hm_p:
        inc hl
        ld (hl),a
        inc hl
        ld (hl),c
        inc hl
        ld (hl),0
        inc hl
        exx
        xor a
        ld (de),a
        inc de
        exx
enf_hm_nx:
        ld a,c
        add a,4
        ld c,a
        djnz enf_hm
        jp enf_end
enf_hm_n:
        add a,e
        jr c,enf_hm_p
        jp enf_ec

enf_vn:                         ; (second set) the vertical maps: y within the play field's lines first
        exx
        ld a,(hl)
        ld c,a
        rla
        sbc a,a
        ld b,a
        ld a,(iy+DR_SY)
        add a,c
        ld c,a
        ld a,(iy+DR_SY+1)
        adc a,b
        jp nz,enf_vh
        ld a,c
        cp PLAY_H+15
        jp nc,enf_vh
        ld a,(hl)
        inc hl
        exx
        add a,d
        ld (hl),a
        exx
        ld a,(hl)
        inc hl
        ldi
        ldi
        ldi
        inc hl
        exx
        or a
        jp m,enf_vn_n
        add a,e
        jp c,enf_off
enf_vn_p:
        inc hl
        ld (hl),a
        inc hl
        ld (hl),c
        inc hl
        ld (hl),0
        inc hl
        exx
        xor a
        ld (de),a
        inc de
        exx
enf_vn_nx:
        ld a,c
        add a,4
        ld c,a
        djnz enf_vn
        jp enf_end
enf_vn_n:
        add a,e
        jr c,enf_vn_p
        jp enf_ec

enf_vm:                         ; (second set) the vertical maps, mirrored
        exx
        ld a,(hl)
        ld c,a
        rla
        sbc a,a
        ld b,a
        ld a,(iy+DR_SY)
        add a,c
        ld c,a
        ld a,(iy+DR_SY+1)
        adc a,b
        jp nz,enf_vh
        ld a,c
        cp PLAY_H+15
        jp nc,enf_vh
        ld a,(hl)
        inc hl
        exx
        add a,d
        ld (hl),a
        exx
        ld a,(hl)
        inc hl
        ldi
        ldi
        ldi
        inc hl
        exx
        cpl
        sub 13
        jp m,enf_vm_n
        add a,e
        jp c,enf_off
enf_vm_p:
        inc hl
        ld (hl),a
        inc hl
        ld (hl),c
        inc hl
        ld (hl),0
        inc hl
        exx
        xor a
        ld (de),a
        inc de
        exx
enf_vm_nx:
        ld a,c
        add a,4
        ld c,a
        djnz enf_vm
        jp enf_end
enf_vm_n:
        add a,e
        jr c,enf_vm_p
        jp enf_ec

enf_vh:                         ; (first set) HL -> the entry: off the play field's lines: its source written
        inc hl                  ; and given back, no row (enr_v, enr_xh)
        inc hl
        ldi
        ldi
        ldi
        inc hl
enf_off1:                       ; (first set) its source given back (enr_hid)
        dec de
        dec de
        dec de
        exx
        jp (ix)
enf_off:                        ; (second set) x off the plane: its y written, no row (enr_xh)
        exx
        jr enf_off1
enf_ec:                         ; (second set) A = x + 256 (x -256..-1): EC from L 100h - st_ecut on (enr_ec)
        exx
        ld c,a
        ld a,(st_ecut)
        add a,c
        jr nc,enf_off1
        ld a,080h
        ld (de),a               ; EC
        inc de
        ld a,c
        add a,32
        exx
        inc hl
        ld (hl),a
        inc hl
        ld (hl),c
        inc hl
        ld (hl),0
        inc hl
        jp (ix)

enf_end:                        ; (second set) HL -> after the rows; the registers as the generic path leaves
        pop de                  ; them: DE -> after the rows, HL n_en, A its rows, C n_en, B the anchor's x
        ld a,l                  ; high byte (0), IX -> after the entries; second set: D the room left, E the
        sub e                   ; cut bits (0), HL -> after the sources, B 0, C the next pattern
        rrca
        rrca
        ld e,a
        push hl
        exx
        push de
        push hl
        pop ix
        exx
        pop hl
        ld a,e
        ld e,0
        exx
        pop de
        ld c,a
        ld hl,n_en
        ld a,(hl)
        add a,c
        ld c,a
        ld a,(b_room)
        sub c
        exx
        ld d,a
        exx
        ld a,c
        sub (hl)
        ld (iy+DR_NROWS),a
        ld (hl),c
        ld b,0
        ret
