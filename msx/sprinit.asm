; msx/sprinit.asm (included by msx/game.asm): the sprite tables at the start, a test build's tag.

; --- sprite tables: both sets cleared (216 at RoboCop's first attribute), a test build's tag in both
si_zero:                        ; BC bytes from HL: 0
        ld (hl),0
        dec bc
        ld a,b
        or c
        ret z
        ld e,l
        ld d,h
        inc de
        ldir
        ret
si_db:                          ; IY -> a draw block: no picture, no rows held in either set
        ld a,0FFh
        ld (iy+DR_SETPIC),a
        ld (iy+DR_SETPIC+1),a
        push iy
        pop hl
        ld de,DR_ROWS
        add hl,de
        ld (hl),a
        ld de,E_SET_ROWS
        add hl,de
        ld (hl),a
        ret

sprites_init:
        ld a,0FFh
        ld (set_comp),a
        ld (set_comp+1),a
        ld (set_rows),a         ; (no rows held yet: a count no picture has)
        ld (set_rows+SET_ROWS),a
        ld hl,sl_blk            ; the slots free, their queues empty
        ld bc,2*SL_LEN+1+2*SPQ_LEN
        call si_zero
        ld hl,db_blk            ; their draw blocks: nothing held in either set
        ld bc,2*DB_LEN
        call si_zero
        ld iy,db_blk
        call si_db
        ld (iy+DR_SLOT),ENE_SLOT0
        ld iy,db_blk+DB_LEN
        call si_db
        ld (iy+DR_SLOT),ENE_SLOT1
        xor a
        ld (en_on),a
        ld (n_en),a
        ld (close_any),a
        ld (e_nb),a
        ld (e_m),a
        ld (en_cut),a
        ld (en_cut+1),a
        ld (n_eb),a
        ld (eb_cnt),a
        ld hl,eb_tab            ; no bullets
        ld b,EB_N*EB_LEN
si_eb:
        ld (hl),a
        inc hl
        djnz si_eb
        ld hl,0
        ld (cut_mask),hl
        xor a
        ld (spr_set),a
        ld hl,03000h+SHOT_SLOT*32   ; the shots' patterns, set 0
        ld de,SPR_SHOTS
        ld b,5
        call si_shots
        ld hl,02000h+SHOT_SLOT*32   ; set 1
        ld de,SPR_SHOTS
        ld b,5
        call si_shots
        ld hl,03000h+EB_SLOT*32 ; the bullets' (kinds 5-13) and the grenade's (14-17), set 0
        ld de,SPR_SHOTS+5*48
        ld b,13
        call si_shots
        ld hl,02000h+EB_SLOT*32 ; set 1
        ld de,SPR_SHOTS+5*48
        ld b,13
        call si_shots
        ld hl,03A00h            ; set 0 attributes
        call si_sat
        ld hl,02A00h            ; set 1
        call si_sat
        ld a,TAGSPR
        or a
        ret z
        ld hl,03000h+60*32      ; set 0 patterns, slots 60-63
        ld de,03800h            ;   colours from attribute 0
        ld bc,03A00h            ;   attributes
        call si_tag
        ld hl,02000h+60*32
        ld de,02800h
        ld bc,02A00h
si_tag:                         ; the tag ("TEST n", tools/mkrom.py --tag n): text over bars
        push bc
        push de
        di
        ld a,7
        call vram_at
        ld hl,tag_pat
        ld bc,08000h+VDP_DATA
        otir
        pop hl
        ld a,7
        call vram_at
        ld bc,04000h+TAG_BG     ; (the darkest entry: the text without bars, 4 sprites)
        call tg_fill
        pop hl
        ld a,7
        call vram_at
        ld hl,tag_sat
        ld bc,01000h+VDP_DATA
        otir
        ld a,216
        out (VDP_DATA),a
        ei
        ret
si_shots:                       ; B patterns from SPR_SHOTS' 48-byte records at DE (offset in its bank)
        push bc                 ; to HL on
        push de
        di
        ld a,7
        call vram_at
        ei
        ld a,SPR_BANK
        ld (BANK_8000),a
        pop hl
        ld de,08000h
        add hl,de
        pop bc
sis1:
        push bc
        ld bc,02000h+VDP_DATA
        otir
        ld bc,16
        add hl,bc
        pop bc
        djnz sis1
        ret
si_sat:
        ld de,4*SPR0
        add hl,de
        di
        ld a,7
        call vram_at
        ld a,216
        out (VDP_DATA),a
        ei
        ret
tag_energy:                     ; a test build: his energy in the tag's fourth sprite (pattern slot 63, both
        ld a,(r_energy)         ; sets) when it changes
        ld hl,tag_e
        cp (hl)
        ret z
        ld (hl),a
        ld c,0                  ; tens
te1:
        cp 10
        jr c,te2
        sub 10
        inc c
        jr te1
te2:
        ld b,a                  ; units
        ld a,c
        ld hl,tag_buf
        call te_glyph
        ld a,b
        call te_glyph
        ld hl,03000h+63*32      ; 1F7E0h
        call te_put
        ld hl,02000h+63*32      ; 1E7E0h
te_put:
        di
        ld a,7
        call vram_at
        ei
        ld hl,tag_buf
        ld bc,02000h+VDP_DATA
        otir
        ret
te_glyph:                       ; A = a digit: its 16 rows at HL (4 blank, 7 of the glyph, 5 blank)
        push bc
        ld e,a
        add a,a
        add a,a
        add a,a
        sub e                   ; 7 digit
        ld e,a
        ld d,0
        ex de,hl
        ld bc,tag_digits
        add hl,bc
        ex de,hl
        xor a
        ld b,4
tg1:
        ld (hl),a
        inc hl
        djnz tg1
        ld b,7
tg2:
        ld a,(de)
        ld (hl),a
        inc hl
        inc de
        djnz tg2
        xor a
        ld b,5
tg3:
        ld (hl),a
        inc hl
        djnz tg3
        pop bc
        ret

tg_fill:                        ; B bytes of colour C to VRAM
        ld a,c
        out (VDP_DATA),a
        djnz tg_fill
        ret
tag_sat:                        ; y = the line + R#23 - 1; patterns 240-252 (slots 60-63): the text, his
        db 4+VIEW_Y-1,16,240,0, 4+VIEW_Y-1,32,244,0, 4+VIEW_Y-1,48,248,0, 4+VIEW_Y-1,72,252,0  ; energy

