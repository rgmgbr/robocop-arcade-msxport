; msx/far27.asm: the twenty-seventh far bank (FAR27_BANK: tools/mkrom.py's twenty-seventh --far; BM1, 2026-11-24),
; mapped at A000h while its code runs: the dome robots' bomb ($1C's, maps 5-7). Lab builds only for now: the Makefile
; adds this bank when RBV is 1 (FAR23 had no room left for it), so RBV 0 builds are unchanged. Reached through
; msx/isr.asm fx_far from msx/far23.asm o1c_open (robot_bomb) msx/bullets.asm eb_update (the ticks),
; msx/boss5.asm and msx/sprinit_far.asm (the clears). Nothing here
; maps A000h nor reads B800h-BFFFh (the MSX Pico+ rule).
        include "main_labels.inc"
        org FAR_AT
j_dbm_new27:  jp dbm_new       ; (msx/far23.asm o1c_open, the working block's robot) robot_bomb and sound $14
j_dbm_upd27:  jp dbm_upd       ; (msx/bullets.asm eb_update) every live bomb's tick (map 5)
j_dbm_clr27:  jp dbm_clr       ; (proj_clear: msx/boss5.asm; the set-up: msx/sprinit_far.asm) every bomb gone (map 5)
j_dbm_pat27:  jp dbm_pat       ; (BM3; msx/sprinit_far.asm, the set-up) the ball's patterns into VRAM (map 5)

; --- (BM1) the dome robots' bomb, the arcade's projectile type 4 (REA: robot_bomb $12598, bomb_tick $12886,
; bomb_fly $1293A, bomb_explode $129EA, proj_hit_robo $5B78; its model is tools/bomb1c.py, exact on walk1). It lives
; in one of the bombs' own DBM_N slots (BM1b: msx/ram.inc DBM_S0-DBM_S3, listed in dbm_sl), as the arcade's lives in its
; projectile table, whose 30 slots never ran out: BM1's eb_tab slots, shared with the troopers' shots, dropped 8 of 26
; openings' bombs. msx/bullets.asm eb_update runs dbm_upd after its bullets (through fx_far). Not drawn (the
; placeholder: eb_tab's sprites are the bullets'; BM2 draws the look the user picks). The slot (DBM_LEN bytes, eb_tab's
; layout +0-+11): +0 DBM_T while it lives (any other value: free); +1 0; +2 x's fraction (its 16.16's high byte: the step 1.375 needs no more);
;   +3 x; +5 y's fraction (high byte); +6 y; +8 +$22 the speed (8.8); +10 in flight y's fraction's low byte, in the
;   burst bomb_explode's calls (1-24: the pose 2 + calls / 4); +11 bit 0 the flight set up (+$1D bit 0), bit 1 the
;   flight's pose (+$12), bit 2 left (+$1D bit 2), bit 3 falling (+$1D bit 3), bit 4 the pose timer +$1E at 1 (else
;   2), bit 5 +$1C bit 0 (on the ground or hit), bit 6 +$1C bit 1 (it hit him), bit 7 the state (+1: 1 the burst).
dbm_new:                        ; (o1c_open's state 5, the working block's robot) robot_bomb: the first free one of
        push ix                 ; the bombs' own slots (none free: no bomb; DBM_N rules that out on map 5) at (x, y -
        ld hl,dbm_sl            ; 24), left when +$40 is 0 ($12614); then its first tick, as task_17 runs after the
        ld b,DBM_N              ; objects in the arcade's tick (eb_update ran before the robots here; it waits while he
dbm_n1:                         ; draws his gun: so does this first tick)
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        cp DBM_T
        jr z,dbm_n1b
        cp DBM_Z                ; (BM2) a slot freed in this tick's dbm_upd is not free yet: the arcade's robot_bomb
        jr nz,dbm_n2            ; runs before task_17 frees it (the objects first), so it takes another slot
dbm_n1b:
        djnz dbm_n1
        jr dbm_n5
dbm_n2:
        push de
        pop ix
        ex de,hl
        xor a
        ld b,DBM_LEN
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

dbm_upd:                        ; (msx/bullets.asm eb_update, after its bullets) every live bomb's tick, in dbm_sl's
        ld a,(st_map)           ; order; map 5 only: elsewhere the slots' bytes are another map's
        cp 5
        ret nz
        ld hl,dbm_sl
        ld b,DBM_N
dbm_u1:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(de)
        cp DBM_T
        jr z,dbm_u3
        cp DBM_Z                ; (BM2) freed in the last tick: free from now, before this tick's robots (robot_bomb
        jr nz,dbm_u2            ; then takes it, as the arcade's takes a slot task_17 freed in the tick before)
        xor a
        ld (de),a
        jr dbm_u2
dbm_u3:
        push hl
        push bc
        push de
        pop ix
        call x_dbm_tick
        call pump               ; (as eb_update does after each slot)
        pop bc
        pop hl
dbm_u2:
        djnz dbm_u1
        ret

dbm_clr:                        ; (proj_clear $2940: msx/boss5.asm; the set-up's "no bullets": msx/sprinit_far.asm)
        ld a,(st_map)           ; every bomb gone; map 5 only (elsewhere the slots' bytes are another map's)
        cp 5
        ret nz
        ld hl,dbm_sl
        ld b,DBM_N
dbm_c1:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        xor a
        ld (de),a
        djnz dbm_c1
        ret

dbm_pat:                        ; (BM3; the set-up, msx/sprinit_far.asm) map 5: the ball's four patterns (the blob BMB,
        ld a,(st_map)           ; tools/msxbomb.py: pose 0's A and B, pose 1's) into sprite patterns BB_PAT-BB_PAT+3 of
        cp 5                    ; both sets (1F000h set 0, 1E000h set 1, as msx/sprinit_far.asm puts the bullets')
        ret nz
        ld a,(sh_8)
        push af
        ld a,BMB_BANK
        call map8
        ld hl,03000h+BB_PAT*32
        call dbp1
        ld hl,02000h+BB_PAT*32
        call dbp1
        pop af
        jp map8
dbp1:
        ld a,7
        call vram_ati
        ld hl,08000h             ; (the blob's start: its patterns)
        ld b,8
dbp2:
        push bc
        ld c,VDP_DATA
        call outi16
        pop bc
        djnz dbp2
        ret

dbm_sl:                         ; the bombs' own slots (msx/ram.inc)
        dw DBM_S0,DBM_S1,DBM_S2,DBM_S3
        if DBM_N != 4
        error "msx/far27.asm: dbm_sl lists 4 slots"
        endif

x_dbm_tick:                     ; bomb_tick $12886, IX -> its slot (dbm_upd, dbm_new; IX kept)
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
        ld (ix+0),DBM_Z         ; (BM2) freed, reusable from the next tick (dbm_upd): the arcade frees it in task_17,
        ret                     ; after the objects, so robot_bomb never reuses it in the same tick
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
