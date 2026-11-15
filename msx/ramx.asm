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
j_en2_rec:   jp x_en2_rec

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

; --- en_rec's search in EN2 (F5a a5, docs/F5_DESIGN.md 2.3; tools/sprblob.py en2_find is its model):
; the working slot's picture (en_type, en_pal +$13, en_f1e +$1E, en_frame, en_face) among its type's
; entries (ty_ix at 8000h, then 7 bytes each from 8044h: type, pal, gun, flags, frames, first id; the
; list ends at another type's entry or FFh): the first whose pal is FFh or +$13, and whose gun is 0, or
; 2 with +$1E 2 and frame - 1 < its frames. Its id: first + frame - 1 with one facing stored (DR_MIR =
; the facing xor the stored one), first + 2 (frame - 1) + the facing with both. Then as ENE's: the
; record (the index at 8000h + the word at 8040h, 3 bytes an id: bank from ene_b, offset) at 8000h,
; DR_BANK, B = n, HL -> m; B = 0 when the type has no picture. IY -> the draw block.
x_en2_rec:
        ld a,(ene_b)
        call map8
        ld hl,(en_type)         ; (L: the type)
        ld h,080h
        ld a,(hl)               ; ty_ix: its first entry
        cp 0FFh
        jr z,e2_none
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de               ; 7 k
        ld de,08044h
        add hl,de               ; -> its entry
        ld a,(en_type)
        ld c,a
e2_next:
        ld a,(hl)
        cp c
        jr nz,e2_none           ; (another type's entry, or the end mark FFh)
        inc hl
        ld a,(hl)               ; pal
        inc a
        jr z,e2_pal             ; (FFh: any)
        dec a
        ld b,a
        ld a,(en_pal)
        cp b
        jr nz,e2_skip
e2_pal:
        inc hl
        ld a,(hl)               ; gun
        or a
        jr z,e2_hit
        ld a,(en_f1e)
        cp 2
        jr nz,e2_skip2
        inc hl
        inc hl
        ld a,(en_frame)
        dec a
        cp (hl)                 ; frame - 1 < its frames
        dec hl
        dec hl
        jr c,e2_hit
e2_skip2:
        dec hl
e2_skip:
        ld de,6                 ; (from its pal: the next entry)
        add hl,de
        jr e2_next
e2_none:
        ld b,0
        ret
e2_hit:                         ; HL -> its gun byte
        inc hl
        ld b,(hl)               ; flags
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = its first id
        ld a,(en_frame)
        dec a
        ld l,a
        ld h,0
        ld a,(en_face)
        and 1
        bit 0,b
        jr nz,e2_one
        add hl,hl               ; both facings: first + 2 (frame - 1) + the facing
        add a,l
        ld l,a
        xor a                   ; (DR_MIR clear)
        jr e2_id
e2_one:
        srl b                   ; one facing: first + frame - 1; mirrored when the facing is not the
        xor b                   ; stored one (flags bit 1)
        and 1
        rrca                    ; (bit 7: DR_MIR's in the word's high byte)
e2_id:
        add hl,de               ; the id
        ld (iy+DR_PIC),l
        or h
        ld (iy+DR_PIC+1),a
        ld e,l
        ld d,h
        add hl,hl
        add hl,de               ; 3 id
        ld de,(08040h)
        add hl,de
        ld de,08000h
        add hl,de               ; -> its index entry
        ld a,(ene_b)
        add a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        call map8               ; its record's bank
        ld (iy+DR_BANK),a
        ld hl,08000h
        add hl,de
        ld b,(hl)
        inc hl                  ; -> m
        ret

; --- the hostage's slot H (F5's b2; docs/F5_DESIGN.md 7.1): en_update calls it after the street slot's
; step while h_on or h_rec is set (maps 2-7 only: the type bank's msx/far6.asm sets them). With h_rec her
; record is spawned once the street slot holds a live $03, her taker come this tick or before (the
; arcade spawns both at one trigger: she runs after him in the tick); then her step as a slot's (cur_slot
; 7), her sprites through the street slot's draw block while he is drawn by the VDP (its DR_ON 0; db_ptr
; gives slot 7 that block, db_own0 her block for the budget and tools/checkframe.py), her block back
; into H_BLK and h_on her en_on.
x_h_step:
        ld a,7
        ld (cur_slot),a
        ld a,(h_on)
        or a
        jr nz,hx_run
        ld a,(sl_blk)           ; (her taker in the street slot: spawned with him, her record + 1 in h_rec)
        or a
        jr z,hx_out
        ld a,(sl_blk+en_type-en_on)
        cp 003h
        jr nz,hx_out
        ld a,(sl_blk+en_dead-en_on)
        or a
        jr nz,hx_out
        ld a,(h_rec)
        dec a
        call en_spawn           ; (the working block: free after the street slot's sl_out)
        xor a
        ld (h_rec),a
        jr hx_go
hx_run:
        ld hl,H_BLK
        ld de,en_on
        call slc_end-2*SL_LEN
        ld a,(en_flash)         ; a hit's flash ticks
        or a
        jr z,hx_go
        dec a
        ld (en_flash),a
hx_go:
        xor a
        ld (en_close),a
        ld (en_hid),a
        call en_wait
        call z,en_step
        ld a,(en_close)
        ld hl,close_any
        or (hl)
        ld (hl),a
        ld a,(db_blk+DR_ON)     ; (the street slot's block: free while her taker is drawn by the VDP)
        or a
        jr nz,hx1
        call en_prep
        ld a,(e_m)
        ld (e_m0),a
        ld hl,H_BLK
        ld (db_own0),hl
hx1:
        ld de,H_BLK
        ld hl,en_on
        call slc_end-2*SL_LEN
        ld a,(H_BLK)
        ld (h_on),a
hx_out:
        xor a
        ld (cur_slot),a
        ret

; (h_step's entry at the overlay's last 3 bytes, RAMX_END - 3: an entry added to the table above would
; move every label after it, and the same-logic check names map 1's words in MAPRAM by them)
        ds RAMX_END-3-$, 0
j_h_step:    jp x_h_step
x_end:
