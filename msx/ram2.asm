; msx/ram2.asm: the code run from RAM, at RAM2_AT up to RAM2_END (msx/equ.inc): the room the fixed code
; banks (16 KiB, full) no longer have. tools/mkrom.py assembles it after msx/game.asm, with that build's
; labels (main_labels.inc), into the ROM bank RAM2_BANK; game.asm's init copies it to RAM2_AT. Its entry
; points are the jump table below, in the order msx/equ.inc names them (mkrom checks: j_NAME at NAME).

        include "main_labels.inc"

        org RAM2_AT
j_cr_init:   jp x_cr_init
j_cr_tick:   jp x_cr_tick
j_cr_feed:   jp x_cr_feed
j_cr_move:   jp x_cr_move
j_cr_airx:   jp x_cr_airx
j_cr_land:   jp x_cr_land
j_en_room:   jp x_en_room
j_fo_patch:  jp x_fo_patch
j_fo_nbr:    jp x_fo_nbr

        include "crates.asm"
        include "fieldnb.asm"

; The enemies' rows that cannot all be drawn (the attribute table's 32 less the tag's and his: a big
; composition of his, a street thug and a gunman falling or lying in slot 1 can pass it even with all
; their pairs cut): a dying enemy gives way, gone at once (slot 1's first, then slot 0's), rather than
; the live one losing its last rows (a thug's legs) or a body drawn in part.
x_en_room:                      ; (robo_sprites, b_room set)
        ld ix,e_nb
        call rows_sum           ; A = the enemies' rows after the budget's cuts
        ld hl,b_room
        cp (hl)
        ret c
        ret z
        ld hl,sl_blk+SL_LEN     ; slot 1 dying?
        ld de,db_blk+DB_LEN
        call xer_one
        ret z
        ld hl,sl_blk            ; slot 0
        ld de,db_blk
xer_one:                        ; HL -> a slot's block, DE -> its draw block: Z when it gave way
        ld a,(hl)
        or a
        jr z,xer_no
        push hl
        ld bc,en_dead-en_on
        add hl,bc
        ld a,(hl)
        pop hl
        or a
        jr z,xer_no
        xor a
        ld (hl),a               ; gone
        ld (de),a               ; (DR_ON: not drawn this tick)
        ret
xer_no:
        or 1
        ret

x_end:
