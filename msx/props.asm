; msx/props.asm (included by msx/game.asm): the stage's props drawn into its play field.

; --- a prop's animated cell (tools/levelprops.py, tools/msxlevel.py's .anim; tools/mkrom.py's AN_*
; and an_data): stage 1's police car is drawn into the tiles, its roof light (the arcade's frames
; 1-4, cells $4DA, $4DB, $4DC, $4DB, 4 ticks each) changed in VRAM by the CPU as the HUD's cells
; are: only the rows and bytes the phases change, in the tick (done when the VBL shows it). The
; V9938's shown page gets it while it holds the cell; the V9958's ring keeps the first phase (the
; light lies under its 8 masked pixels).
an_init:
        ld a,AN_TICKS
        ld (an_tick),a
        xor a
        ld (an_phase),a
        ret

an_update:
        if AN_ON
        ld hl,an_tick
        dec (hl)
        ret nz
        ld (hl),AN_TICKS
        ld a,(an_phase)
        inc a
        cp AN_PH
        jr c,anu1
        xor a
anu1:
        ld (an_phase),a
        ld c,a
        ld a,(is9958)
        or a
        ret nz
        ld hl,AN_COL*16         ; the cell's x in the shown page: its map x less the page's base,
        ld de,(d_base)          ; 0-240
        or a
        sbc hl,de
        ret c
        ld a,h
        or a
        ret nz
        ld a,l
        cp 241
        ret nc
        srl a                   ; x / 2: the byte
        add a,AN_B0
        ld e,a
        ld d,0
        ld hl,(AN_ROW*16+AN_R0)*128
        add hl,de               ; the first byte within the page (under 8000h)
        ld a,h
        rlca
        rlca
        and 3
        ld b,a
        ld a,(d_page)
        add a,a
        add a,b
        ld (an_hi),a            ; A16-A14
        ld a,h
        and 03Fh
        ld d,a
        ld e,l                  ; DE = A13-A0
        ld a,c
        ld hl,an_data
        ld bc,AN_NR*AN_NB
        or a
        jr z,anu3
anu2:
        add hl,bc
        dec a
        jr nz,anu2
anu3:
        ld b,AN_NR
anu4:                           ; a row's AN_NB bytes
        push bc
        di
        ld a,(an_hi)
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a        ; R#14 = A16-A14
        ld a,e
        out (VDP_CTRL),a
        ld a,d
        or 040h
        out (VDP_CTRL),a        ; write from A13-A0
        ei
        ld bc,AN_NB*256+VDP_DATA
        otir
        ex de,hl
        ld bc,128
        add hl,bc
        bit 6,h
        jr z,anu5
        res 6,h
        ld a,(an_hi)
        inc a
        ld (an_hi),a
anu5:
        ex de,hl
        pop bc
        djnz anu4
        endif
        ret
