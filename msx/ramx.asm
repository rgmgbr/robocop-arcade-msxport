; msx/ramx.asm: the code overlay of maps 2-7, run from MAPRAM at RAMX_AT up to RAMX_END (msx/equ.inc;
; docs/F5_DESIGN.md 1.3). tools/mkrom.py (--ramx) assembles it after msx/game.asm with that build's
; labels (main_labels.inc) into RAM2's bank at RAMX_SRC, after RAM3's room; x_game_init
; (msx/gameinit_far.asm) copies it to RAMX_AT at the start of every map but 1. In map 1 MAPRAM holds
; the map's words there: the fixed code calls in only behind a test of a byte outside MAPRAM (DR_MIR,
; which only maps 2-7 set). Its entry points are the jump table below, in the order msx/equ.inc names
; them (mkrom checks: j_NAME at NAME). The hot code of maps 2-7 goes here, not into the fixed code.

        include "main_labels.inc"

        org RAMX_AT
j_outm32:    jp x_outm32

; --- a mirrored pattern (F5a a4, docs/F5_DESIGN.md 2.2): DE -> a pool entry's 32 pattern bytes at
; A000h (en_upload's pool_src_e; the VRAM address set): bytes 0-15 are the left column's 16 lines,
; 16-31 the right's. Sent as bitrev(16-31), then bitrev(0-15): the right column mirrored becomes the
; left. Each 16-byte half lies within one 256-byte page (a pool entry's place is a multiple of 16:
; ENE's 48-byte entries from a bank's start, EN2's tight pool), so the source steps with INC E. 38 T a
; byte (outi32: 18). AF, DE, HL changed.
x_outm32:
        push de
        ld hl,16
        add hl,de
        ex de,hl                ; DE -> bytes 16-31
        ld h,BITREV/256
        call om16               ; the right column, mirrored: the new left
        pop de                  ; bytes 0-15: the new right
om16:
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ld a,(de)
        inc e
        ld l,a
        ld a,(hl)
        out (VDP_DATA),a
        ret

x_end:
