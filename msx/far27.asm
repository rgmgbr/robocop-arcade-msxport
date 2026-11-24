; msx/far27.asm: the twenty-seventh far bank (FAR27_BANK: tools/mkrom.py's twenty-seventh --far; BM1, 2026-11-24),
; mapped at A000h while its code runs: the dome robots' bomb ($1C's, maps 5-7). Lab builds only for now: the Makefile
; adds this bank when RBV is 1 (FAR23 had no room left for it), so RBV 0 builds are unchanged. Reached through
; msx/isr.asm fx_far from msx/far23.asm o1c_open (robot_bomb) and msx/bullets.asm eb_update (its tick). Nothing here
; maps A000h nor reads B800h-BFFFh (the MSX Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j_dbm_new27:  jp dbm_new       ; (msx/far23.asm o1c_open, the working block's robot) robot_bomb and sound $14
j_dbm_tick27: jp x_dbm_tick    ; (msx/bullets.asm eb_update) its tick, IX -> its eb_tab slot

; --- (BM1) the dome robots' bomb, the arcade's projectile type 4 (REA: robot_bomb $12598, bomb_tick $12886,
; bomb_fly $1293A, bomb_explode $129EA, proj_hit_robo $5B78; its model is tools/bomb1c.py, exact on walk1). It lives
; in a bullet slot of eb_tab, type DBM_T, as the arcade's lives in its projectile table: msx/bullets.asm eb_update
; runs its tick here (through fx_far) and eb_place draws it in flight as a bullet (the placeholder: direction 0's
; sprite; the burst is not drawn; BM2 draws both). The slot (EB_LEN bytes):
;   +0 DBM_T; +1 0 (the sprite's direction); +2 x's fraction (its 16.16's high byte: the step 1.375 needs no more);
;   +3 x; +5 y's fraction (high byte); +6 y; +8 +$22 the speed (8.8); +10 in flight y's fraction's low byte, in the
;   burst bomb_explode's calls (1-24: the pose 2 + calls / 4); +11 bit 0 the flight set up (+$1D bit 0), bit 1 the
;   flight's pose (+$12), bit 2 left (+$1D bit 2), bit 3 falling (+$1D bit 3), bit 4 the pose timer +$1E at 1 (else
;   2), bit 5 +$1C bit 0 (on the ground or hit), bit 6 +$1C bit 1 (it hit him), bit 7 the state (+1: 1 the burst);
;   +12 0 (msx/ebkind.asm: no spark).
dbm_new:                        ; (o1c_open's state 5, the working block's robot) robot_bomb: the first free slot
        push ix                 ; (none free: no bomb) at (x, y - 24), left when +$40 is 0 ($12614); then its first
        ld ix,eb_tab            ; tick, as task_17 runs after the objects in the arcade's tick (eb_update ran before
        ld de,EB_LEN            ; the robots here; it waits while he draws his gun: so does this first tick)
        ld b,EB_N
dbm_n1:
        ld a,(ix+0)
        or a
        jr z,dbm_n2
        add ix,de
        djnz dbm_n1
        jr dbm_n5
dbm_n2:
        push ix
        pop hl
        ld b,e
dbm_n3:
        ld (hl),a
        inc hl
        djnz dbm_n3
        ld (ix+0),DBM_T
        ld hl,(en_x)
        ld (ix+3),l
        ld (ix+4),h
        ld hl,(en_y)
        ld de,-24
        add hl,de
        ld (ix+6),l
        ld (ix+7),h
        ld a,(en_burst)
        or a
        jr nz,dbm_n4
        set 2,(ix+11)
dbm_n4:
        ld a,(r_seq)
        and 3
        call z,x_dbm_tick
dbm_n5:
        ld a,014h               ; (robot_open's sound $14, with or without a bomb)
        call sfx
        pop ix
        ret

x_dbm_tick:                     ; bomb_tick $12886, IX -> its slot (msx/bullets.asm eb_update through fx_far; IX kept)
        bit 7,(ix+11)
        jp nz,dbm_x
        bit 0,(ix+11)           ; bomb_fly $1293A: its first call +$22 6.0 (the pose timer 2: bit 4 clear)
        jr nz,dbm_f1
        set 0,(ix+11)
        ld (ix+8),0
        ld (ix+9),6
dbm_f1:
        ld l,(ix+8)             ; the move P = +$22 x 240 rising, x 288 falling (16.16 in C:D:E): +$22 x 256 -+ +$22
        ld h,(ix+9)             ; x 16 (x 32)
        ld e,l
        ld d,h
        xor a
        ld b,4
        bit 3,(ix+11)
        jr z,dbm_f2
        inc b
dbm_f2:
        sla e
        rl d
        rla
        djnz dbm_f2
        ld c,a
        bit 3,(ix+11)
        jr nz,dbm_f3
        xor a                   ; rising: P = S x 256 - S x 16; y - P
        sub e
        ld e,a
        ld a,l
        sbc a,d
        ld d,a
        ld a,h
        sbc a,c
        ld c,a
        ld a,(ix+10)
        sub e
        ld (ix+10),a
        ld a,(ix+5)
        sbc a,d
        ld (ix+5),a
        ld l,(ix+6)
        ld h,(ix+7)
        ld b,0
        sbc hl,bc
        jr dbm_f4
dbm_f3:
        ld a,l                  ; falling: P = S x 256 + S x 32; y + P
        add a,d
        ld d,a
        ld a,h
        adc a,c
        ld c,a
        ld a,(ix+10)
        add a,e
        ld (ix+10),a
        ld a,(ix+5)
        adc a,d
        ld (ix+5),a
        ld l,(ix+6)
        ld h,(ix+7)
        ld b,0
        adc hl,bc
dbm_f4:
        ld (ix+6),l
        ld (ix+7),h
        ld (ix+8),d             ; +$22 = P >> 8
        ld (ix+9),c
        ld a,c                  ; falling from the call whose move is under 1 px (P & $F0000 = 0)
        and 0Fh
        jr nz,dbm_f5
        set 3,(ix+11)
dbm_f5:
        ld a,(ix+2)             ; x +- 1.375 ($16000)
        ld l,(ix+3)
        ld h,(ix+4)
        ld de,1
        bit 2,(ix+11)
        jr nz,dbm_f6
        add a,60h
        adc hl,de
        jr dbm_f7
dbm_f6:
        sub 60h
        sbc hl,de
dbm_f7:
        ld (ix+2),a
        ld (ix+3),l
        ld (ix+4),h
        ld a,(ix+11)            ; the pose 0/1 every 2 calls (+$1E 2, 1)
        xor 10h
        bit 4,a
        jr nz,dbm_f8
        xor 2
dbm_f8:
        ld (ix+11),a
        ld de,(cam_x)           ; freed out of the camera + [0, 272) on either axis ($FF8F7C = cam_x + 256,
        or a                    ; $FF8F7E = cam_y; HL = x)
        sbc hl,de
        dec h
        call dbm_out
        jr nc,dbm_free
        ld l,(ix+6)
        ld h,(ix+7)
        ld de,(cam_y)
        or a
        sbc hl,de
        call dbm_out
        jr c,dbm_ph
dbm_free:
        ld (ix+0),0
        ret
dbm_out:                        ; HL: NC when 272 or more (unsigned)
        ld de,272
        or a
        sbc hl,de
        ret
dbm_x:
        ld a,(ix+10)            ; bomb_explode $129EA: the first call sound $25; the pose 2 + calls / 4 (2 for 3 calls,
        or a                    ; 3-7 for 4 each); freed at the 24th call
        jr nz,dbm_x1
        push ix
        ld a,025h
        call sfx
        pop ix
        xor a
dbm_x1:
        inc a
        ld (ix+10),a
        cp 24
        jr nc,dbm_free
dbm_ph:
        bit 5,(ix+11)           ; while it lives: the ground probe until on the ground (ground_probe $1C32 at (x, y):
        jr nz,dbm_h             ; a solid cell, gnd_probe not 0; map 5's seventh block as o1cw1's): y - 24, the burst,
        ld l,(ix+3)             ; no test of him that tick
        ld h,(ix+4)
        ld a,h
        cp 7
        jr nz,dbm_g1
        ld h,1
dbm_g1:
        ld e,(ix+6)
        ld d,(ix+7)
        push ix
        call gnd_probe
        pop ix
        or a
        jr z,dbm_h
        set 5,(ix+11)
        ld l,(ix+6)
        ld h,(ix+7)
        ld de,-24
        add hl,de
        ld (ix+6),l
        ld (ix+7),h
        jr dbm_b
dbm_h:
        bit 6,(ix+11)           ; then his body until one hit (proj_hit_robo $5B78: box_hit $7DC2 with bomb_boxes
        ret nz                  ; $CADA, poses 0-1 (0, 0, 8, 8), 2-7 (0, 0, 24, 24)); a hit: his loss (player_loss
        call robo_body          ; $735E takes D7: walk1's three hits took 3 each) x DAMAGE_X, the burst (in the air:
        ld l,(ix+3)             ; its y kept)
        ld h,(ix+4)
        ld (bx_b),hl
        ld l,(ix+6)
        ld h,(ix+7)
        ld (bx_b+2),hl
        ld a,8
        bit 7,(ix+11)
        jr z,dbm_h1
        ld a,24
dbm_h1:
        ld (bx_b+4),a
        ld (bx_b+5),a
        call box_hit
        ret z
        ld a,(ix+11)
        or 60h
        ld (ix+11),a
        push ix
        ld a,3*DAMAGE_X
        call robo_loss
        pop ix
dbm_b:
        bit 7,(ix+11)           ; state 1 (a burst on the ground goes on)
        ret nz
        set 7,(ix+11)
        ld (ix+10),0
        ret
        if $ > 0B800h
        error "msx/far27.asm: code at B800h on (the MSX Pico+ rule)"
        endif
