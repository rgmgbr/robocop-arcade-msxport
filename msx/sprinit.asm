; msx/sprinit.asm (included by msx/game.asm): a test build's tag (the sprite tables' start is
; msx/sprinit_far.asm's, in the far bank). Assembled only with TAGSPR (msx/equ.inc; 0 since test28,
; the test number now shows in the HUD).
        if TAGSPR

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
        endif
