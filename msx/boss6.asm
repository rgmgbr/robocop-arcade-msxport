; msx/boss6.asm (included by msx/far20.asm, run from FAR20_BANK at A000h; M6a4): map 6's two robots, $2A v2 and
; $2C v2 (boss6_spawn $C1E8, obj_2a $BFD2, obj_2c $B606, boss_pair_bar $9BF6; docs/dossiers/F11_map6.md 5): their
; logic, a tick at a time, and the ENEMY bar's choice. tools/boss6sim.py is the same logic in Python, exact tick for
; tick against MAME's w2 (2,516 of 2,516 ticks each, 94 of 94 shots, lobs and shells, every stomp); its docstring names
; the routines. $2A's logic is msx/boss5.asm's (F10d: map 5's $2D, the same obj_2a) at variant 2; $2C's is
; msx/ed25.asm's walk and gun (map 7's $25, ED-209's $B772 gun) at obj_2c's variant 2: 48 ticks still facing right,
; then right first, 144 px each way, a stride every 9 ticks (FUN_B956), the gun every 64 ticks, no shell walking left.
; Places are 80 % of the arcade's about the feet, as every ED-209's (the user's rule, 2026-11-22).
;
; Not here yet (M6c): the boss point (t02_map6 $980E), their pictures (their own sets, M6a5: the blobs B6C and B6A
; with boss6_cells.inc's tables, tools/msxboss6.py), hits, touch, voices and the clear. Map 6's st_bbank stays 0.
;
; The records: tile numbers 424-459 of the tile cache's slot table (map 6 has 126 tiles; the cage's statistics take
; 492-511, msx/cagevdp.asm CG_ST)
B6O:       equ tc_slot+424      ; (M6b4b: 424, past map 6's 421 tiles with the lasers' cells)
a6_x:      equ B6O             ; $2A: word world x (its feet)
a6_y:      equ B6O+2           ; word world y
a6_f:      equ B6O+4           ; its body's frame 1-8 (+$12)
a6_face:   equ B6O+5           ; 1: it faces left (+$14)
a6_act:    equ B6O+6           ; its action 0-2 (+$18)
a6_tk:     equ B6O+7           ; word: +$1A
a6_str:    equ B6O+9           ; the ticks to its next stride (+$1C)
a6_x0:     equ B6O+10          ; word: where its walk began (+$3A)
a6_hp:     equ B6O+12          ; its energy (+$17; 0: its death script)
a6_vx:     equ B6O+13          ; this tick's stride (-16, 0, +16)
a6_die:    equ B6O+14          ; 0 alive; else its death script's next pair + 1 (FFh: gone)
a6_dw:     equ B6O+15          ; the pair's ticks left
C6O:       equ B6O+16
c6_x:      equ C6O             ; $2C: the same, then its gun
c6_y:      equ C6O+2
c6_f:      equ C6O+4
c6_face:   equ C6O+5
c6_act:    equ C6O+6
c6_tk:     equ C6O+7
c6_str:    equ C6O+9
c6_x0:     equ C6O+10
c6_hp:     equ C6O+12
c6_vx:     equ C6O+13
c6_die:    equ C6O+14
c6_dw:     equ C6O+15
c6_gc:     equ C6O+16          ; its gun's counter (+$46)
c6_gf:     equ C6O+17          ; its gun's frame 1-3 (+$38)
c6_dir:    equ C6O+18          ; its shells' direction (+$45)
B6_END:    equ C6O+19
        if B6_END > tc_slot+492
        error "msx/boss6.asm: the records reach the cage's statistics (tc_slot + 492)"
        endif
A6_X:      equ 735             ; boss6_spawn: $2A v2 at (735, 480), $2C v2 at (287, 480)
C6_X:      equ 287
B6_Y:      equ 480
        if DIFF == 0
A6_HP:     equ 25              ; energy_by_difficulty, class 2: $2A 25/50/50/75, $2C 15/30/30/45
C6_HP:     equ 15
        endif
        if DIFF == 1
A6_HP:     equ 50
C6_HP:     equ 30
        endif
        if DIFF == 2
A6_HP:     equ 50
C6_HP:     equ 30
        endif
        if DIFF == 3
A6_HP:     equ 75
C6_HP:     equ 45
        endif

; --- boss6_spawn: both records (their first run the tick after)
x_b6_init:
        ld hl,B6O
        ld b,B6_END-B6O
b6i0:
        ld (hl),0
        inc hl
        djnz b6i0
        ld hl,A6_X
        ld (a6_x),hl
        ld hl,C6_X
        ld (c6_x),hl
        ld hl,B6_Y
        ld (a6_y),hl
        ld (c6_y),hl
        ld a,A6_HP
        ld (a6_hp),a
        ld a,C6_HP
        ld (c6_hp),a
        ld a,1
        ld (c6_gf),a
        ret

; --- a tick: $2A, then $2C (the arcade's slots 0 and 1). A = the robots still there (0: both gone)
x_b6_tick:
        call a6_tick
        call c6_tick
x_b6_left:
        ld c,0
        ld a,(a6_die)
        inc a
        jr z,b6t1
        inc c
b6t1:
        ld a,(c6_die)
        inc a
        jr z,b6t2
        inc c
b6t2:
        ld a,c
        ret

; --- boss_pair_bar ($9BF6): the ENEMY bar shows $2A's energy unless $2C is there with more (or $2A is gone).
; A = the energy shown (0: neither there)
x_b6_bar:
        ld a,(c6_die)
        inc a
        ld c,0
        jr z,b6b1
        ld a,(c6_hp)
        ld c,a
b6b1:
        ld a,(a6_die)
        inc a
        ld a,c
        ret z
        ld a,(a6_hp)
        cp c
        ret nc
        ld a,c
        ret

; ===== $2A v2 (obj_2a, actions $C1DC; msx/boss5.asm's b5_logic at variant 2)
a6_tick:
        ld a,(a6_die)
        or a
        jr nz,a6_death
        ld a,(a6_hp)
        or a
        jr nz,a6_logic
        ld a,1
        ld (a6_die),a
        xor a
        ld (a6_dw),a
a6_death:
        ld hl,a6_die
        ld de,a6_dw
        ld bc,a6_face
        jp b6_death

a6_logic:
        ld a,(a6_act)
        or a
        jr nz,a6_walk
        ld hl,(a6_tk)           ; 0 ($BFF0): on its first tick frame 1, facing left, +$3A x, 120 ticks (v2)
        ld a,h
        or l
        jr nz,a6a1
        inc a
        ld (a6_f),a
        ld (a6_face),a
        ld hl,(a6_x)
        ld (a6_x0),hl
        ld hl,120
a6a1:
        dec hl
        ld (a6_tk),hl
        ld a,h
        or l
        ret nz
        inc a
        ld (a6_act),a
        ret
a6_walk:                        ; 1 left, 2 right: 144 px from where it began (v2), a stride every 9 ticks
        ld hl,a6_tk
        call b6_wbeg
        xor a
        ld (a6_vx),a
        ld hl,(a6_x)
        ld de,(a6_x0)
        call b6_far
        jr c,a6w3
        ld hl,a6_act            ; that far: the other action, nothing else this tick
        jp b6_turn
a6w3:
        ld hl,a6_str
        ld a,(hl)
        or a
        jr z,a6w4
        dec (hl)
        jr a6_attack
a6w4:
        ld a,(a6_act)
        call b6_sv
        ld (a6_vx),a
        ld hl,a6_f
        ld de,a6_face
        call b6_stride
        ld a,8
        ld (a6_str),a
a6_attack:                      ; v2a_attack ($C0CA), then the mover's stride
        call a6_fire
        ld hl,a6_x
        ld a,(a6_vx)
        jp b6_move

a6_fire:                        ; +$1C 4 on frame 1 or 5 ($BDBC 0): it faces him; walking left a type-8 shot
        ld a,(a6_str)           ; (obj_muzzle's $6F92 record: speed 64, direction 0, mirrored), walking right a
        cp 4                    ; type-7 lob ($718: speed 24) from $BE06 - (40, 34), + this tick's stride
        ret nz
        ld a,(a6_f)
        cp 1
        jr z,a6f0
        cp 5
        ret nz
a6f0:
        ld hl,(rx)              ; +$14: he is left of it (rx < x)
        ld de,(a6_x)
        or a
        sbc hl,de
        ld a,0
        rla
        ld (a6_face),a
        ld a,(a6_f)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld a,(a6_act)
        cp 1
        jr nz,a6_lob
        push de                 ; proj_spawn's view gate on the arcade's place (x +- 58), as msx/boss5.asm's
        ld bc,58
        call a6_place0
        call b6_out
        pop de
        ret c
        ld hl,a6_shot
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        call a6_place0
        ld a,(a6_face)          ; direction 0, mirrored: 8
        add a,a
        add a,a
        add a,a
        ld c,8
        ld b,64
        jp b6_pj
a6_lob:
        push de                 ; (the view gate on the arcade's place: x +- ($BE06's 35 - 40) + the stride)
        ld bc,-5 & 0FFh
        call a6_place0
        ld a,(a6_vx)
        call b6_addx
        call b6_out
        pop de
        ret c
        ld hl,a6_lobt
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        call a6_place0
        ld a,(a6_vx)
        call b6_addx
        ld a,(a6_face)          ; 11 when he is left of it (its facing then), else 13
        add a,a
        ld c,a
        ld a,0Dh
        sub c
        ld c,7
        ld b,24
        jp b6_pj

a6_place0:                      ; C = dx (facing right), B = dy: HL = x +- dx, DE = y + dy
        ld a,(a6_face)
        ld hl,(a6_x)
        ld de,(a6_y)
        jp b6_place

a6_shot:                        ; by body 1-8: the type-8 shot's place from the feet ($6F92 at 80 %, msx/boss5.asm's)
        db 46,-42, 46,-44, 46,-46, 46,-46, 46,-42, 46,-44, 46,-46, 46,-46
a6_lobt:                        ; by body 1-8: the type-7 lob's place from the feet ($BE06 - (40, 34) at 80 %)
        db -4,-86, -4,-89, -4,-91, -4,-91, -4,-86, -4,-89, -4,-91, -4,-91

; ===== $2C v2 (obj_2c, ed209_actions $B946; the smoke and the retreat are variant 1's only)
c6_tick:
        ld a,(c6_die)
        or a
        jr nz,c6_death
        ld a,(c6_hp)
        or a
        jr nz,c6_logic
        ld a,1
        ld (c6_die),a
        xor a
        ld (c6_dw),a
c6_death:
        ld hl,c6_die
        ld de,c6_dw
        ld bc,c6_face
        jp b6_death

c6_logic:
        ld a,(c6_act)
        or a
        jr nz,c6_walk
        ld hl,(c6_tk)           ; 0 ($B688): first tick frame 1, facing variant & 1 (right), gun frame 1, 48 ticks
        ld a,h
        or l
        jr nz,c6a1
        inc a
        ld (c6_f),a
        ld (c6_gf),a
        xor a
        ld (c6_face),a
        ld hl,(c6_x)
        ld (c6_x0),hl
        ld hl,48
c6a1:
        dec hl
        ld (c6_tk),hl
        ld a,h
        or l
        ret nz
        ld a,2                  ; then action = its variant: right first
        ld (c6_act),a
        ret
c6_walk:                        ; 1 ($B6FC) left, 2 ($B888) right: 144 px ($B76C[2]), then the gun
        ld hl,c6_tk
        call b6_wbeg
        xor a
        ld (c6_vx),a
        ld hl,(c6_x)
        ld de,(c6_x0)
        call b6_far
        jr c,c6w3
        ld hl,c6_act
        jp b6_turn
c6w3:
        ld hl,c6_str
        ld a,(hl)
        or a
        jr z,c6w4
        dec (hl)
        jr c6_attack
c6w4:
        ld a,(c6_act)           ; FUN_B956: +$1C 8, the frame, the stomp's sound
        call b6_sv
        ld (c6_vx),a
        ld hl,c6_f
        ld de,c6_face
        call b6_stride
        ld a,8
        ld (c6_str),a
c6_attack:
        call c6_gun
        ld hl,c6_x
        ld a,(c6_vx)
        jp b6_move

c6_gun:                         ; FUN_B772: every 64 ticks at 32 the aim, at 32, 28 and 24 a shell (type 5), none
        ld hl,c6_gc             ; while v2 walks left
        ld a,(hl)
        or a
        jr nz,c6g1
        ld a,64
c6g1:
        dec a
        ld (hl),a
        cp 32
        jr z,c6_aim
        cp 28
        jr z,c6_fire
        cp 24
        ret nz
        jr c6_fire
c6_aim:                         ; obj_dir16 from (x, y - 80): $BDC6's facing, direction and gun frame
        ld hl,(c6_x)
        ld (en_x),hl
        ld hl,(c6_y)
        ld de,-80
        add hl,de
        ld (en_y),hl
        call en_dir16
        and 15
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,c6_aims
        add hl,de
        ld a,(hl)
        ld (c6_face),a
        inc hl
        ld a,(hl)
        ld (c6_dir),a
        inc hl
        ld a,(hl)
        ld (c6_gf),a
c6_fire:                        ; at the gun's place + its frame's muzzle (dx mirrored), + this tick's stride
        ld a,(c6_act)
        dec a
        ret z                   ; (v2 walking left: no shell)
        ld a,(c6_gf)            ; proj_spawn's view gate on the arcade's place: x +- ($BE06's 35 + $BE26's dx)
        dec a                   ; + the stride (its y always in the view at the fight's floor)
        ld e,a
        ld d,0
        ld hl,c6_mz100
        add hl,de
        ld c,(hl)
        ld a,(c6_face)
        ld hl,(c6_x)
        ld de,(c6_y)
        call b6_place
        ld a,(c6_vx)
        call b6_addx
        call b6_out
        ret c
        ld a,(c6_f)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,c6_gun_at
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        ld a,(c6_gf)
        dec a
        add a,a
        ld e,a
        ld hl,c6_muzzle
        add hl,de
        ld a,(hl)
        add a,c
        ld c,a
        inc hl
        ld a,(hl)
        add a,b
        ld b,a
        ld a,(c6_face)
        ld hl,(c6_x)
        ld de,(c6_y)
        call b6_place
        ld a,(c6_vx)
        call b6_addx
        call b6_clampx
        ld a,(c6_dir)
        ld c,5
        jp eb_fire              ; (its view gate, as proj_spawn's: no shell, no sound past the view's edge)

c6_aims:                        ; $BDC6 by direction 0-15: its facing, the shells' direction, the gun frame
        db 0,1,1,0, 0,1,1,0, 0,2,2,0, 0,3,3,0, 0,3,3,0, 1,5,3,0, 1,6,2,0, 1,7,1,0
        db 1,7,1,0, 1,7,1,0, 1,7,1,0, 1,7,1,0, 1,7,1,0, 0,1,1,0, 0,1,1,0, 0,1,1,0
c6_gun_at:                      ; $BE06 at 80 % by body frame 1-8 (msx/ed25.asm e5_gun_at)
        db 28,-59, 28,-62, 28,-64, 28,-64, 28,-59, 28,-62, 28,-64, 28,-64
c6_muzzle:                      ; $BE26 at 80 % by gun frame 1-3
        db 14,4, 7,18, -5,30
c6_mz100:                       ; the arcade's $BE06 + $BE26 dx by gun frame 1-3 (35 + 18, 9, -6: the view gate)
        db 53,44,29

; ===== shared by both
b6_wbeg:                        ; HL -> +$1A: on a walk's first tick +$1A 1 and +$3A = x (HL + 3 is +$3A, HL - 7 x)
        ld a,(hl)
        inc hl
        or (hl)
        ret nz
        dec hl
        ld (hl),1
        ld de,-7
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld bc,9
        add hl,bc
        ld (hl),e
        inc hl
        ld (hl),d
        ret
b6_far:                         ; HL = x, DE = +$3A: NC when |x - +$3A| >= 144 ($C0C4[2], $B76C[2])
        or a
        sbc hl,de
        call c,neg_hl
        ld de,144
        or a
        sbc hl,de
        ret
b6_turn:                        ; HL -> its action: the other one, +$1A 0 (HL + 1)
        ld a,(hl)
        xor 3
        ld (hl),a
        inc hl
        xor a
        ld (hl),a
        inc hl
        ld (hl),a
        ret
b6_sv:                          ; A = the action: A = this tick's stride (1: -16, 2: +16)
        dec a
        ld a,-16
        ret z
        ld a,16
        ret
b6_stride:                      ; A = the stride, HL -> the frame, DE -> the facing: the frame + 1 walking its
        rlca                    ; facing's way, else - 1 (1-8 round); its stomp on frames 1 and 5: sound $20
        and 1                   ; (1: to the left)
        ex de,hl
        cp (hl)
        ex de,hl
        jr nz,b6s1
        inc (hl)
        ld a,(hl)
        cp 9
        jr c,b6s2
        ld (hl),1
        jr b6s2
b6s1:
        dec (hl)
        jr nz,b6s2
        ld (hl),8
b6s2:
        ld a,(hl)
        cp 1
        jr z,b6s3
        cp 5
        ret nz
b6s3:
        ld a,020h
        jp sfx
b6_move:                        ; HL -> x, A = the stride: x + A (the mover)
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld a,(hl)
        add a,e
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,d
        ld (hl),a
        ret
b6_addx:                        ; HL + A (signed)
        push de
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        pop de
        ret
b6_place:                       ; A = the facing, HL = x, DE = y, C = dx (facing right), B = dy: HL = x +- dx,
        or a                    ; DE = y + dy
        ld a,c
        jr z,b6p1
        neg
b6p1:
        call b6_addx
        ex de,hl
        ld a,b
        call b6_addx
        ex de,hl
        ret
b6_clampx:                      ; HL = a world x (80 %) kept in the camera's view (the arcade's place passed the gate:
        push af                 ; its 80 % place, nearer the feet, may lie a few pixels past the view's edge, where
        push de                 ; eb_fire would drop a shot the arcade makes)
        ex de,hl
        ld hl,(cam_x)
        inc h                   ; (the view's left: cam_x + 256)
        push hl
        ex de,hl
        or a
        sbc hl,de               ; x - the left
        jr c,b6c_lo
        ld a,h
        or a
        jr nz,b6c_hi
        add hl,de
        pop de
        jr b6c_end
b6c_lo:
        pop hl
        jr b6c_end
b6c_hi:
        pop hl
        ld de,255
        add hl,de
b6c_end:
        pop de
        pop af
        ret
b6_out:                         ; HL = a world x: carry when it lies out of the camera's view (cam_x + 256, 256 px)
        ld de,(cam_x)
        or a
        sbc hl,de
        ld de,256
        or a
        sbc hl,de
        ret c
        ld a,h
        or a
        ret z
        scf
        ret

; --- proj_spawn ($6FB2) as msx/boss5.asm b5_pj: A = the direction, C = the type, HL = x, DE = y, B = the speed:
; eb_fire's record (the first free one; none: none, as the arcade's 20 slots full), then its velocity: the speed
; through proj_speed_by_dip ($768A: Hard + a quarter, Hardest + a half; not for type 7) x the direction's units
b6_pj:
        call b6_clampx
        push af
        push hl
        ld ix,eb_tab
        ld hl,EB_LEN
        ex de,hl
        ld a,EB_N
b6j1:
        inc (ix+0)
        dec (ix+0)
        jr z,b6j2
        add ix,de
        dec a
        jr nz,b6j1
        pop hl
        pop af
        ret
b6j2:
        ex de,hl
        pop hl
        pop af
        push ix
        push bc
        call eb_fire
        pop bc
        pop ix
        ld a,(ix+0)
        cp c
        ret nz                  ; (not made: out of the view)
        ld e,b
        ld a,c
        cp 7
        jr z,b6j3
        if DIFF == 2
        srl b
        srl b
        ld a,e
        add a,b
        ld e,a
        endif
        if DIFF == 3
        srl b
        ld a,e
        add a,b
        ld e,a
        endif
b6j3:
        ld d,0                  ; DE = the speed
        ld a,(ix+1)
        add a,a
        ld c,a
        ld b,0
        ld hl,b6_units
        add hl,bc
        ld a,(hl)
        inc hl
        push hl
        call b6_mul
        ld (ix+8),l
        ld (ix+9),h
        pop hl
        ld a,(hl)
        call b6_mul
        ld (ix+10),l
        ld (ix+11),h
        ret
b6_mul:                         ; HL = A (signed) x DE (DE kept)
        or a
        push af
        jp p,b6m1
        neg
b6m1:
        ld hl,0
        ld b,8
b6m2:
        add hl,hl
        rla
        jr nc,b6m3
        add hl,de
b6m3:
        djnz b6m2
        pop af
        ret p
        ld a,h
        cpl
        ld h,a
        ld a,l
        cpl
        ld l,a
        inc hl
        ret
b6_units:                       ; $70D2's units by direction (msx/bullets.asm eb_vel's)
        db 48,0, 45,24, 34,45, 24,59, 0,64, -19,59, -34,45, -45,24
        db -48,0, -45,-24, -34,-45, -19,-59, 0,-64, 19,-59, 34,-45, 45,-24

; --- the death script (obj_step6 $4DAA, death_scripts $4FB8 -> $50BC for both): HL -> its die byte, DE -> the pair's
; ticks, BC -> its facing (x at BC - 5, y at BC - 3): a pair a step, an explosion (kind 2, sound $25) at $5206's place
; (80 %) from its feet, then t + 1 ticks; after the 32nd it is gone (FFh)
b6_death:
        ld a,(hl)
        inc a
        ret z                   ; (gone)
        ld a,(de)
        or a
        jr z,b6d1
        dec a
        ld (de),a
        ret
b6d1:
        ld a,(hl)
        cp 33
        jr c,b6d2
        ld (hl),0FFh
        ret
b6d2:
        inc (hl)
        push bc                 ; A = the pair + 1
        ld c,a
        ld b,0
        ld hl,b6_dtab-1
        add hl,bc
        ld a,(hl)
        ld (de),a
        ld hl,b6_boom-2
        add hl,bc
        add hl,bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        pop hl                  ; HL -> its facing
        ld a,(hl)
        dec hl
        dec hl
        ld d,(hl)
        dec hl
        ld e,(hl)               ; DE = y
        dec hl
        push de
        ld d,(hl)
        dec hl
        ld e,(hl)
        ex de,hl                ; HL = x
        pop de
        call b6_place
        jp ex_spawn             ; (msx/weapons.asm x_ex_spawn: a sprite explosion; sound $25 there)

b6_dtab:                        ; $50BC's t by pair (F2, t; the explosion kind 2 each), t + 1 ticks
        db 2,2,2,2,4,2,4,2,4,2,2,2,2,4,2,2,4,2,4,2,2,4,2,4,2,2,2,2,6,2,2,4
b6_boom:                        ; $5206 by pair at 80 %: dx (facing right), dy (msx/ed25.asm e5_boom's)
        db 0,13, 19,6, -19,6, 35,10, -35,10, 6,-3, -6,-3, 13,-19, -13,-19, 0,13, 19,6, -19,6, 35,10, -35,10
        db 0,-26, 13,-32, -13,-32, 6,-3, -6,-3, 0,-38, 16,-45, -16,-45, 13,-19, -13,-19, 0,-51, 10,-54
        db -10,-54, 22,-58, -22,-58, 0,-26, 13,-32, -13,-32
