; msx/rjcmeet.inc: rj_cmeet, the dome robots' region against a fighter's cell (msx/rbjob.inc's, F10f4). Included
; by msx/rbjob.inc in place and, in M6_ON 1 builds, by msx/far28.asm (the fighters' dry pass, M6b3b).
        if M6_ON
rj_cmeet:                       ; (M6b2b) NZ when the cell meets the robots' region: LVD + 0-4 (LV_ANY), map 6's RG6 (+5); BC kept
        push bc
        call rjc6
        call z,rjc_b6           ; (M6c2c) map 6's fight: the two robots' boxes too
        pop bc
        ret
rjc6:
        ld hl,LV_ANY
        ld de,LVD
        ld a,(st_map)
        cp 6
        if M7_ON                ; (F12a) maps 6 and 7, the vertical maps (st_map >= 6)
        jr c,rjc60
        else
        jr nz,rjc60
        endif
        ld hl,RG6+5
        ld de,RG6
rjc60:
        ld a,(hl)
        or a
        ret z
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld hl,(cr_strip)
        or a
        sbc hl,de
        ld de,15
        add hl,de
        ex de,hl
        pop hl
        ld b,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld c,(hl)
        ld l,a
        ld h,0
        push bc
        ld bc,15
        add hl,bc
        pop bc
        ex de,hl
        or a
        sbc hl,de
        jr nc,rjc6n
        ld a,(cr_row)           ; (M6S2i; FIX29 on every map) the cell's page line is its row * 16 (modulo 256), as the
        add a,a                 ; copies' DY (msx/fighters.inc ffw_cp); RG6's and LVD's lines are page lines. The row
        add a,a                 ; itself was compared, so a cell hardly ever met the region by its lines: on map 6 the
        add a,a                 ; laser's cells went over a burst (the turbo R's x 21-27 at tick 779, dr185-190)
        add a,a
        sub b
        add a,15
        ld b,a
        ld a,c
        add a,15
        cp b
        jr c,rjc6n
        jr z,rjc6n
        or 1
        ret
rjc6n:
        xor a
        ret
rjc_b6:                         ; (M6c2c) NZ when map 6's fight on the V9958 has a robot's box (B6_RG, msx/boss6.asm
        ld a,(st_map)           ; b6_reg) met by the cell
        cp 6
        jr nz,rjc6n
        ld a,(ED_PH)
        cp 2
        jr nz,rjc6n
        ld a,(is9958)
        or a
        ret z
        ld hl,B6_RG+5
        ld de,B6_RG
        call rjc60
        ret nz
        ld hl,B6_RG+11
        ld de,B6_RG+6
        jp rjc60
        else
rj_cmeet:                       ; (F10f4; x_ff_job's dry pass) NZ when the cell (cr_strip's map x; its page line, cr_row *
        ld a,(LV_ANY)           ; 16 modulo 256; 16 x 16) meets the robots' region (LVD + 0-4, sb_region's: x word, page
        or a                    ; line, width, lines; the lines modulo 256)
        ret z
        ld hl,(cr_strip)
        ld de,(LVD)
        or a
        sbc hl,de
        ld de,15
        add hl,de               ; (x - its x + 15: under its width + 15)
        push hl
        ld a,(LVD+3)
        ld l,a
        ld h,0
        ld de,15
        add hl,de
        ex de,hl
        pop hl
        or a
        sbc hl,de
        jr nc,rjc_no
        ld a,(LVD+2)
        ld b,a
        ld a,(cr_row)           ; (FIX29) the cell's page line: row * 16, as the copies' DY (msx/fighters.inc ffw_cp). The
        add a,a                 ; row itself was compared with LVD's page line, so on maps 5 and 7 a cell hardly ever
        add a,a                 ; met the robots' pictures by its lines (M6S2i found it on map 6's RG6)
        add a,a
        add a,a
        sub b
        add a,15
        ld b,a
        ld a,(LVD+4)
        add a,15
        cp b
        jr c,rjc_no
        jr z,rjc_no
        or 1
        ret
rjc_no:
        xor a
        ret
        endif
