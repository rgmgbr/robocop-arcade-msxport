; (F12a2, from msx/fighters.inc) the cages' meeting with a fighter's cell (M6b5): ff_cgm's body after its entry's
; checks, fcg_cache and fcg_side. Inline in FAR28 (msx/fighters.inc) with M7_ON 0, the product's bytes; with M7_ON 1 in
; FAR29 (msx/far29.asm j29_cgm, j29_cgc, j29_cgs), as FAR28 is full with map 7's fighters' tables. Maps 6-7 only: FAR28's
; ff_cgm leaves on its entry's checks on every other map, with the same instructions.
fcg_in:
        push ix
        ld ix,LVD
        call fcg_b
        jr nz,fcg_r
        ld ix,CG2
        call fcg_b
        if M7_ON                ; (FIX38) and map 7's CG3 and CG4 (never drawn on map 6): a fighter's cell over a cage held
        jr nz,fcg_r             ;   by CG3 or CG4 was copied as if none were there, its cached tile over the cage's right
        ld ix,CG3               ;   side (the HB-F1XDJ's r9: x 48 at d0352, d0354, d0700, d0704; lift 3's cage in CG3)
        call fcg_b
        jr nz,fcg_r
        ld ix,CG4
        call fcg_b
        endif
fcg_r:
        pop ix
        ret
fcg_0:
        xor a
        ret
fcg_b:                          ; IX -> a block: A = 0, Z: its box drawn does not meet the cell; else A = 1 or 2, NZ
        ld a,(ix+3)
        or a
        ret z
        ld c,a
        ld b,0
        ld l,(ix+0)
        ld h,(ix+1)
        ld de,(cr_strip)
        or a
        sbc hl,de               ; HL = bx - cx
        push hl
        add hl,bc               ; HL = bx + bw - cx: the box ends right of the cell's left when > 0
        bit 7,h
        jp nz,fcg_zp
        ld a,h
        or l
        jp z,fcg_zp
        ex (sp),hl
        ld de,-16
        add hl,de               ; bx - cx - 16: the box starts right of the cell when >= 0
        pop de                  ; DE = bx + bw - cx
        bit 7,h
        jp z,fcg_z
        ld a,(cr_row)           ; s = the cell's page line - the box's, modulo 256
        add a,a
        add a,a
        add a,a
        add a,a
        sub (ix+2)
        ld b,(ix+4)             ; B = the box's lines
        cp b
        jr nc,fcg_l1
        ld (FG_U),a             ; (the cell's row 0 under the box's row s: rows 0 to min(16, lines - s))
        ld c,a
        ld a,b
        sub c
        cp 16
        jr c,fcg_l0
        ld a,16
fcg_l0:
        ld (FG_C1),a
        xor a
        ld (FG_C0),a
        jr fcg_y
fcg_l1:
        neg                     ; (the box's line 0 at the cell's row 256 - s, when under 16)
        cp 16
        jp nc,fcg_z
        ld (FG_C0),a
        add a,b
        jr c,fcg_l2
        cp 16
        jr c,fcg_l3
fcg_l2:
        ld a,16
fcg_l3:
        ld (FG_C1),a
        xor a
        ld (FG_U),a
fcg_y:
        ld a,(FG_C0)            ; (no row under it: none)
        ld c,a
        ld a,(FG_C1)
        cp c
        jp z,fcg_z
        ld a,d                  ; the box's last byte the cell's first,
        or a
        jp nz,fcg_2
        ld a,e
        cp 2
        jp nz,fcg_2
        ld a,(ix+12)            ; and its cage's column 31 on the cell's column 0: the lift's x - 271 + 31
        and 15
        cp 15
        jp z,fcg_2
        ld l,a
        ld h,0
        add hl,hl
        ld e,l
        ld d,h                  ; DE = 2 k
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de               ; HL = 14 k (msx/lift_far.asm LF_LEN)
        ld de,LF_RAM+2
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,-240
        add hl,de
        ld de,(cr_strip)
        or a
        sbc hl,de
        jp nz,fcg_2
        ld a,(ix+3)             ; the cache: its x + the width - 2; its ring line (origin + FG_U) mod CG_RN
        sub 2
        ld c,a
        if M7_ON                ; (F12c40) the block's own cache by +12 bits 7-6, as msx/cagevdp.asm cg_cx: 00 CG_CX0,
        ld a,(ix+12)            ;   10 CG_CX1, 01 CG_CX2, 11 CG_CX3. Bit 7 alone sent a CG_CX3 block's columns 32-33 into
        and 0C0h                ;   CG_CX1's cache: the right cache kept stale ones, and its box's column 33 showed them
        ld e,CG_CX0             ;   (map 7's columns 49, 145 and 241)
        jr z,fcg_c7
        ld e,CG_CX1
        cp 080h
        jr z,fcg_c7
        ld e,CG_CX2
        cp 040h
        jr z,fcg_c7
        ld e,CG_CX3
fcg_c7:
        ld a,e
        add a,c
        else
        ld a,(ix+12)
        rlca
        ld a,CG_CX0
        jr nc,fcg_c
        ld a,CG_CX1
fcg_c:
        add a,c
        endif
        ld (FG_CX),a
        ld a,(FG_U)
        add a,(ix+11)
fcg_m:
        cp CG_RN
        jr c,fcg_m1
        sub CG_RN
        jr fcg_m
fcg_m1:
        ld (FG_CL),a
        ld a,1
        or a
        ret
fcg_2:
        ld a,2
        or a
        ret
fcg_zp:
        pop hl
fcg_z:
        xor a
        ret

fcg_cache:                      ; the cell's first byte (columns 0-1), its rows FG_C0 to FG_C1 - 1, into the block's
        ld de,(cr_tile)         ; cache at FG_CX, FG_CL on (page 2): one HMMM, two across the ring's end
        ld hl,tc_slot           ; (SPD4 V1) a tile the cache lacks is loaded by the CPU with the VDP idle (msx/tiles.asm):
        add hl,de               ; the copy before may still run, as the walk no longer waits on each one
        ld a,(hl)
        inc a
        call z,vdp_wait
        call tc_get             ; A = its slot in the tile cache
        ld e,a
        and 15
        rlca
        rlca
        rlca
        rlca
        ld (cr_cb),a            ; SX = 16 (slot mod 16)
        ld a,e
        and 0F0h
        ld hl,FG_C0
        add a,(hl)
        ld (cr_cb+2),a          ; SY = 512 + 16 (slot / 16) + C0
        ld a,(FG_CX)
        ld (cr_cb+4),a          ; DX
        xor a
        ld (cr_cb+1),a
        ld (cr_cb+5),a
        ld (cr_cb+9),a
        ld (cr_cb+11),a
        ld (cr_cb+12),a
        ld (cr_cb+13),a
        ld a,2
        ld (cr_cb+3),a
        ld (cr_cb+7),a
        ld (cr_cb+8),a          ; NX = 2
        ld a,0D0h
        ld (cr_cb+14),a
        ld a,(FG_C1)
        sub (hl)
        ld b,a                  ; B = the rows
        ld a,(FG_CL)
        ld c,a                  ; C = the ring's line
        add a,b
        sub CG_RN
        jr c,fcc_go
        jr z,fcc_go
        push af                 ; (past the ring's end: its first part to the end, then the rest from line 0)
        ld a,CG_RN
        sub c
        ld b,a
        call fcc_go
        ld a,(cr_cb+2)
        add a,b
        ld (cr_cb+2),a
        pop af
        ld b,a
        ld c,0
fcc_go:                         ; C = the ring's line, B = the rows
        ld a,b
        ld (cr_cb+10),a
        ld a,c
        add a,CG_CY-512
        ld (cr_cb+6),a
        push bc
        ld hl,cr_cb
        call vdp_cmd            ; (SPD4 V1) issued once the last command ends: the walk does not wait on this one
        pop bc
        ret

fcg_side:                       ; this side's copy, cr_cb set: the cell's rows above and below the box whole (HMMM),
        ld a,(cr_cb+2)          ; its rows under it from its column 1 (LMMM, 15 px): column 0 is the cage's column 31.
        ld (FG_SY),a            ; Each pixel written takes its last value at once (no picture shows the cage cut)
        ld a,(cr_cb+6)
        ld (FG_DY),a
        ld a,(FG_C0)
        ld c,a
        ld b,0
        call fcg_hm
        ld a,(FG_C1)
        ld b,a
        ld a,16
        sub b
        ld c,a
        call fcg_hm
        ld hl,(cr_cb)
        inc hl
        ld (cr_cb),hl
        ld hl,(cr_cb+4)
        inc hl
        ld (cr_cb+4),hl
        ld a,15
        ld (cr_cb+8),a
        ld a,090h               ; (LMMM, IMP)
        ld (cr_cb+14),a
        ld a,(FG_C0)
        ld b,a
        ld a,(FG_C1)
        sub b
        ld c,a
        call fcg_go
        if CGM_FAR              ; (F12a2) in FAR29: back to FAR28's stub, which goes on with the walk
        ret
        else
        jp ffw_ns
        endif
fcg_hm:                         ; B = the first row, C = the rows (0: none): HMMM, 16 px
        ld a,16
        ld (cr_cb+8),a
        ld a,0D0h
        ld (cr_cb+14),a
fcg_go:                         ; B = the first row, C = the rows (0: none): cr_cb's command on them
        ld a,c
        or a
        ret z
        ld (cr_cb+10),a
        ld a,(FG_SY)
        add a,b
        ld (cr_cb+2),a
        ld a,(FG_DY)
        add a,b
        ld (cr_cb+6),a
        ld hl,cr_cb
        call vdp_cmd            ; (SPD4 V1) issued once the last command ends: the walk does not wait on this one
        ret
