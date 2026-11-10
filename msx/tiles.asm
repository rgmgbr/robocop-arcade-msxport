; msx/tiles.asm (included by msx/game.asm): the tile cache (engine 2, docs/ENGINE2_PLAN.md 2.2).

; --- the tile cache, robocop2's (clock replacement): the stage's tiles stay in the ROM (banks
; TILE_BANK on, tools/mkrom.py's strips: 16 tiles a strip of 2048 bytes, a line of the 16 tiles'
; 8 bytes each 128) and TC_SLOTS slots of VRAM (x = 16 (s mod 16), y = 512 + 16 (s / 16): lines
; 512-767) hold those the scroll draws from. A tile comes in when a column job wants it and no slot
; holds it: the slot the clock's hand reaches with its reference bit clear (each one passed loses
; its bit), its 16 lines written by the CPU while the VDP is idle (issue_tile's callers only issue
; with it idle). Lines 768-959 are free for engine 2.
; (TC_SLOTS, 255: slot 255 would be tc_slot's "none"; defined in ram.inc, before its tables)

tc_init:                        ; no tile in any slot
        ld hl,tc_slot
        ld de,tc_slot+1
        ld bc,TC_TILES-1
        ld (hl),0FFh
        ldir
        ld hl,tc_tile
        ld de,tc_tile+1
        ld bc,2*TC_SLOTS-1
        ld (hl),0FFh
        ldir
        ld hl,tc_ref
        ld de,tc_ref+1
        ld bc,TC_SLOTS-1
        ld (hl),0
        ldir
        xor a
        ld (tc_hand),a
        ret

tc_get:                         ; DE = a tile: A = the slot holding it (loaded now if none did); DE kept
        ld hl,tc_slot
        add hl,de
        ld a,(hl)
        cp 0FFh
        jr z,tcg_load
        ld c,a                  ; held: its reference bit set
        ld b,0
        ld hl,tc_ref
        add hl,bc
        ld (hl),1
        ret
tcg_load:
        push hl                 ; (-> tc_slot[the tile])
        ld a,(tc_hand)          ; the clock: the first slot from the hand with its bit clear, the bits
tcg1:                           ; passed cleared
        ld c,a
        ld b,0
        ld hl,tc_ref
        add hl,bc
        ld a,(hl)
        or a
        jr z,tcg2
        dec a                   ; (2: held by msx/bikevdp.asm, passed as it is)
        jr nz,tcg1p
        ld (hl),a
tcg1p:
        ld a,c
        inc a
        cp TC_SLOTS
        jr c,tcg1
        xor a
        jr tcg1
tcg2:
        ld (hl),1               ; the victim, C: referenced from now
        ld a,c
        inc a
        cp TC_SLOTS
        jr c,tcg3
        xor a
tcg3:
        ld (tc_hand),a
        ld hl,tc_tile           ; its old tile no longer held
        add hl,bc
        add hl,bc
        push hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        inc a
        jr nz,tcg4
        ld a,h
        inc a
        jr z,tcg5               ; (none)
tcg4:
        push de
        ld de,tc_slot
        add hl,de
        ld (hl),0FFh
        pop de
tcg5:
        pop hl                  ; tc_tile[the victim] = the tile
        ld (hl),e
        inc hl
        ld (hl),d
        pop hl                  ; tc_slot[the tile] = the victim
        ld (hl),c
        push de
        push bc
        call tc_load
        pop bc
        pop de
        ld a,c
        ret

tc_load:                        ; DE = a tile, C = a slot: its 16 lines of 8 bytes into the slot
        ld a,d                  ; (the strip: tile / 16; its bank TILE_BANK + strip / 4, at 8000h)
        ld b,e
        srl a
        rr b
        srl a
        rr b
        srl a
        rr b
        srl a
        rr b                    ; B = the strip
        ld a,b
        srl a
        srl a
        add a,TILE_BANK
        call map8
        ld a,b
        and 3
        add a,a
        add a,a
        add a,a                 ; (strip mod 4) x 2048 = x 8 in H
        add a,080h
        ld h,a
        ld a,e
        and 15
        add a,a
        add a,a
        add a,a
        ld l,a                  ; HL -> the tile's first line (8000h + (strip mod 4) 2048 + 8 k)
        ld a,c                  ; its VRAM: 10000h + (16 (slot / 16) + line) x 128 + 8 (slot mod 16)
        and 0F0h                ; (A16 = 1; A15-A14 of (16 (slot / 16)) x 128, < 8000h)
        ld e,a
        ld d,0
        ex de,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; 16 (slot / 16) x 128 = (slot & F0h) x 128 / 16... (slot & F0h) x 8
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; (slot & F0h) x 128
        ld a,c
        and 15
        add a,a
        add a,a
        add a,a
        add a,l
        ld l,a                  ; + 8 (slot mod 16)
        ex de,hl                ; DE = the slot's first line's offset in 10000h-1FFFFh, HL -> the ROM
        ld b,16
tcl1:
        push bc
        ld a,d
        rlca
        rlca
        and 3
        or 4                    ; A16-A14
        di
        out (VDP_CTRL),a
        ld a,08Eh
        out (VDP_CTRL),a
        ld a,e
        out (VDP_CTRL),a
        ld a,d
        and 03Fh
        or 040h
        out (VDP_CTRL),a
        ei
        ld c,VDP_DATA
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        outi
        ld bc,128-8             ; the next line of the strip
        add hl,bc
        ex de,hl
        ld bc,128               ; and of the slot
        add hl,bc
        ex de,hl
        pop bc
        djnz tcl1
        ret
