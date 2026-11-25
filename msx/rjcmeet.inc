; msx/rjcmeet.inc: rj_cmeet, the dome robots' region against a fighter's cell (msx/rbjob.inc's, F10f4). Included
; by msx/rbjob.inc in place and, in M6_ON 1 builds, by msx/far28.asm (the fighters' dry pass, M6b3b).
        if M6_ON
rj_cmeet:                       ; (M6b2b) NZ when the cell meets the robots' region: LVD + 0-4 (LV_ANY), map 6's RG6 (+5); BC kept
        push bc
        call rjc6
        pop bc
        ret
rjc6:
        ld hl,LV_ANY
        ld de,LVD
        ld a,(st_map)
        cp 6
        jr nz,rjc60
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
        ld a,(cr_row)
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
        else
rj_cmeet:                       ; (F10f4; x_ff_job's dry pass) NZ when the cell (cr_strip's map x, cr_row's page line, 16 x
        ld a,(LV_ANY)           ; 16) meets the robots' region (LVD + 0-4, sb_region's: x word, page line, width, lines;
        or a                    ; the lines modulo 256)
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
        ld a,(cr_row)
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
