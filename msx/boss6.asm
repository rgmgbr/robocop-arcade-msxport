; msx/boss6.asm (included by msx/far20.asm, run from FAR20_BANK at A000h; M6a4): map 6's two robots, $2A v2 and
; $2C v2 (boss6_spawn $C1E8, obj_2a $BFD2, obj_2c $B606, boss_pair_bar $9BF6; docs/dossiers/F11_map6.md 5): their
; logic, a tick at a time, and the ENEMY bar's choice. tools/boss6sim.py is the same logic in Python, exact tick for
; tick against MAME's w2 (2,516 of 2,516 ticks each, 94 of 94 shots, lobs and shells, every stomp); its docstring names
; the routines. $2A's logic is msx/boss5.asm's (F10d: map 5's $2D, the same obj_2a) at variant 2; $2C's is
; msx/ed25.asm's walk and gun (map 7's $25, ED-209's $B772 gun) at obj_2c's variant 2: 48 ticks still facing right,
; then right first, 144 px each way, a stride every 9 ticks (FUN_B956), the gun every 64 ticks, no shell walking left.
; Places are 80 % of the arcade's about the feet, as every ED-209's (the user's rule, 2026-11-22).
;
; M6c2b (at the file's end): the boss point (t02_map6 $980E), the spawn, the fight's frame, the homes, the loader and
; the away mode. Not here yet: the pictures' job (M6c2b's rest), the V9938 (M6c3), hits, touch, voices and the clear
; (M6c4).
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

; ===== (M6c2b) the boss point, the fight's frame, the homes, the loader and the away mode (docs/M6C_DESIGN.md 7)
; t02_map6 $980E: the camera at y 256 and x >= 128 (the arcade's $100 and $180) is T, once no crates' explosion is
; under way (its bytes, ED_PH + 2 on, become the boss's): every lock (cam_blk |= 0Fh, the arcade's $FFB540 |= $0F)
; and the tune's fade (task_01 $2B88). T + 63: the boss tune ($38: the MSX's 2), boss6_spawn and the ENEMY bar; from
; then on (state 4) the locks 0 every tick, both robots' logic and boss_pair_bar's choice. (M6c3) The V9938 draws
; them too: page builds parked for the job (b6_park), the flip held for a reveal (x_b6_rv).
B6Q_T:     equ ED_PH+3          ; word: the ticks since T (no bm_tick once ED_PH is set: msx/ed209.asm zxt1)
B6_SBD:    equ 0C892h           ; the dome robots' boxes drawn (msx/rbjob.inc SB_D = RB_TK + 1 with M6_ON, FAR23's
B6_SBN:    equ 2                ;   labels; RB_N 2): 5 bytes each, an x of FFFFh none
B6_LIFT2:  equ LF_RAM+2*14      ; lift 2's slot (+4 its y; lift_records: x 288, top 488, bottom 632)
B6_L2TOP:  equ 488
; the pictures' state, past the records (the tile cache's table at tiles 459-477: none of map 6's)
B6J:       equ B6_END
b6_aw:     equ B6J              ; 1: away (RoboCop rides or rode lift 2): page 3's homes given back
b6_lf:     equ B6J+1            ; 3: what each home holds: picture (1-8 a body, 1-3 a gun) + 16 if facing left; FFh none
b6_lk:     equ B6J+4            ; the load under way: its home (FFh none), what it loads, its piece, past its last
b6_lw:     equ B6J+5            ;   piece, its line
b6_lp:     equ B6J+6
b6_le:     equ B6J+7
b6_ll:     equ B6J+8
b6_bud:    equ B6J+9            ; word: the bytes left this tick
b6_pw:     equ B6J+11           ; the piece: its bytes a line, its lines, its home's x, its home's line (word), its
b6_ph:     equ B6J+12           ;   bytes' offset in its blob (word), its blob's first bank
b6_px:     equ B6J+13
b6_pl:     equ B6J+14
b6_po:     equ B6J+16
b6_pb:     equ B6J+18
B6J_END:   equ B6J+19
        if B6J_END > tc_slot+492
        error "msx/boss6.asm: the pictures' state reaches the cage's statistics (tc_slot + 492)"
        endif
B6_CHAIN:  equ 12               ; (M6c2d) the job's cells and pieces chained a feed call, each waited for (x_b6_feed)
B6_POLL:   equ 64               ;   up to this many polls of the VDP each
B6_CHUNK:  equ 1024             ; the bytes loaded a tick, whole lines (msx/ed209.asm ED_CHUNK)
B6_R8X:    equ 2                ; (M6c2e) the R800's chunk: B6_R8X times B6_CHUNK
; The homes (V9958; decision 2, one body slot a robot):
; - the tile cache's slots of rows 0-5, columns 3-15 (page 2's x 48-255, lines 512-607), held from the spawn as rb_h6
;   holds RB5's shelf (78 of the 94 spare at 7F and on lift 2's ride, M6c2b's count): $2C's body at x 48 (columns
;   3-8), the scratch at x 144 (columns 9-15: 112 x 96, for the pictures' job);
; - page 3's dome robots' windows and scratch (lines 864-911, written only while a dome robot is drawn: M6c2b's watch),
;   while no dome robot is drawn: $2A's 12 strips in two columns of 84 px (x 0-167, 8 lines each), $2C's gun at x 168.
B6H_CX:    equ 48
B6H_CL:    equ 512
B6H_AL:    equ 864
B6H_GX:    equ 168

x_b6_vt:
        ld a,(ED_PH)
        or a
        jr nz,b6v_on
        ld hl,(cam_y)           ; (phase 0) the boss point
        ld de,256
        or a
        sbc hl,de
        ret nz
        ld hl,(cam_x)
        ld de,128
        or a
        sbc hl,de
        ret c
        ld a,(ED_PH+2)          ; (bm_on: a crates' explosion under way keeps its bytes)
        or a
        ret nz
        ld a,1
        ld (ED_PH),a
        ld a,MQ_FADE
        ld (mus_q),a
        ld hl,0
        ld (B6Q_T),hl
        ld hl,B6J               ; home, no home loaded, no load
        ld (hl),0
        inc hl
        ld b,B6J_END-B6J-1
k6z0:
        ld (hl),0FFh
        inc hl
        djnz k6z0
b6v_lk:
        ld a,0Fh                ; every lock
        ld hl,cam_blk
        or (hl)
        ld (hl),a
        ret
b6v_on:
        cp 2
        jr nc,b6_fight
        call b6v_lk
        call b6_fill            ; (M6c2c) the ring's missing columns before the spawn
        ld hl,(B6Q_T)
        inc hl
        ld (B6Q_T),hl
        ld de,63
        or a
        sbc hl,de
        ret c
        ld a,2                  ; T + 63: the boss tune and boss6_spawn (their first tick T + 64)
        ld (ED_PH),a
        ld (mus_q),a
        call b6_hold
        call b6_init6
        call x_b6_init
        call x_b6_bar           ; (hud_enemy_init: the bar, its cell the energy >> 3)
        ld (b_hp),a
        srl a
        srl a
        srl a
        jr nz,k6v1
        inc a
k6v1:
        ld (b_step),a
        ld a,1
        ld (b_on),a
        ret
b6_fight:
        cp 3
        ret nc                  ; (the clear: M6c4)
        xor a                   ; (state 4) the locks 0 every tick
        ld (cam_blk),a
        call x_b6_tick
        call x_b6_bar
        ld (b_hp),a
        push ix
        call b6_away
        call b6_susp            ; (M6c2c) the dome robots' suspension, the fill, the pictures
        call b6_ldr
        call b6_fill
        call b6_dinv
        call b6_pic
        call b6_park            ; (M6c3) the V9938: a page build parked for the job
        call b6_reg
        pop ix
        ret

b6_hold:                        ; the tile cache's rows 0-5, columns 3-15 held (tc_ref 2, no tile: msx/rbjob.inc rb_h6)
        ld c,3
k6h0:
        ld a,c
        and 15
        cp 3
        jr c,k6h2
        ld l,c
        ld h,0
        ld de,tc_ref
        add hl,de
        ld (hl),2
        ld l,c
        ld h,0
        add hl,hl
        ld de,tc_tile
        add hl,de
        ld e,(hl)
        ld (hl),0FFh
        inc hl
        ld d,(hl)
        ld (hl),0FFh
        ld a,e
        and d
        inc a
        jr z,k6h2
        ld hl,tc_slot
        add hl,de
        ld (hl),0FFh
k6h2:
        inc c
        ld a,c
        cp 6*16
        jr c,k6h0
        ret

b6_away:                        ; (decision 6) away once RoboCop rides lift 2 or a dome robot is drawn (M6c2b's run: the
        ld a,(b6_aw)            ; 6F one stays drawn at 7F, its job writing page 3's windows about once a second); home
        or a                    ; again once he is off it on 7F's floor, lift 2 at its top and no dome robot drawn
        jr nz,b6w_back
        call b6_dome
        jr nz,b6w_go
        ld a,(r_f236)
        bit 4,a
        ret z
        ld a,(lf_slot)
        cp 2
        ret nz
b6w_go:
        ld a,1
        ld (b6_aw),a
        ld a,0FFh               ; page 3's homes given back: what they held is lost
        ld (b6_lf),a
        ld (b6_lf+2),a
        ld a,(b6_lk)
        cp 1
        ret z                   ; ($2C's body's load goes on: its home is the tile cache's)
        ld a,0FFh
        ld (b6_lk),a
        ret
b6w_back:
        ld a,(r_f236)
        bit 4,a
        ret nz
        ld hl,(ry)
        ld de,B6_Y
        or a
        sbc hl,de
        ret nz
        ld hl,(B6_LIFT2+4)
        ld de,B6_L2TOP
        or a
        sbc hl,de
        ret nz
        call b6_dome
        ret nz
        xor a
        ld (b6_aw),a
        ret
b6_dome:                        ; NZ when a dome robot is drawn (SB_D: an x not FFFFh) within the rows the ring holds
        push ix                 ; (M6c2c: its top's map line in (16 dr0 - 96, 16 dr1 + 16), a box of 48 lines at most:
        ld ix,B6_SBD            ; msx/rbjob.inc sb_wh). "Drawn", for the away mode, means in view or in the rows next
        ld b,B6_SBN
k6w1:
        ld a,(ix+0)
        and (ix+1)
        inc a
        jr z,k6w2
        ld l,(ix+2)
        ld h,(ix+3)
        ld de,96
        add hl,de
        push hl
        ld a,(dr0)
        call k6_x16
        dec h
        ex de,hl
        pop hl
        or a
        sbc hl,de
        jr c,k6w2
        jr z,k6w2
        ld a,(dr1)
        inc a
        call k6_x16
        dec h
        ld e,(ix+2)
        ld d,(ix+3)
        or a
        sbc hl,de
        jr c,k6w2
        jr z,k6w2
        pop ix
        or 1
        ret
k6w2:
        ld de,5
        add ix,de
        djnz k6w1
        pop ix
        xor a
        ret

; the loader: B6_CHUNK bytes a tick, whole lines; each home loaded with what its robot shows now ($2C's body first,
; then $2A's, then $2C's gun), the left facing a line read backwards with its nibbles swapped (msx/boss5.asm b5_ldr)
b6_ldr:
        ld hl,B6_CHUNK
        ld a,(cpu_r8)           ; (M6c2e) the R800: B6_R8X times the bytes
        or a
        jr z,k6l_z
        ld hl,B6_CHUNK*B6_R8X
k6l_z:
        ld (b6_bud),hl
k6l0:
        ld a,(b6_lk)
        inc a
        jr nz,b6l_line
        ld c,0                  ; (M6c2d: $2A's strips, then $2C's body, then its gun: the smaller body's pose shows
        call b6_want            ; first, its job running while the bigger one loads)
        jr c,b6l_new
        ld c,1
        call b6_want
        jr c,b6l_new
        ld c,2
        call b6_want
        ret nc
b6l_new:                        ; C = the home, B = what it gets
        ld hl,b6_lf
        ld e,c
        ld d,0
        add hl,de
        ld (hl),0FFh
        ld a,c
        ld (b6_lk),a
        ld a,b
        ld (b6_lw),a
        xor a
        ld (b6_ll),a
        ld a,c
        or a
        jr nz,k6n1
        ld a,b                  ; $2A: its body's 12 strips (b6a_sb)
        and 15
        dec a
        add a,a
        ld e,a
        ld hl,b6a_sb
        add hl,de
        ld a,(hl)
        ld (b6_lp),a
        inc hl
        add a,(hl)
        ld (b6_le),a
        jr b6l_line
k6n1:
        ld a,b                  ; $2C: one cell (bodies 0-7, guns 8-10)
        and 15
        dec a
        bit 1,c
        jr z,k6n2
        add a,8
k6n2:
        ld (b6_lp),a
        inc a
        ld (b6_le),a
b6l_line:
        ld a,(b6_lp)
        ld hl,b6_le
        cp (hl)
        jr c,k6l2
        ld a,(b6_lk)            ; (done: the home holds it)
        ld e,a
        ld d,0
        ld hl,b6_lf
        add hl,de
        ld a,(b6_lw)
        ld (hl),a
        ld a,0FFh
        ld (b6_lk),a
        jp k6l0
k6l2:
        call b6_piece
        ld hl,(b6_pl)           ; its line's VRAM line
        ld a,(b6_ll)
        ld e,a
        ld d,0
        add hl,de
        ld a,l                  ; A16-A14: the line >> 7
        rla
        ld a,h
        rla
        push af
        ld a,l                  ; A13-A0: (line mod 128) x 128 + x / 2
        and 127
        srl a
        ld h,a
        ld a,(b6_px)
        rra
        ld l,a
        pop af
        call vram_ati
        ld a,(b6_pw)            ; its bytes a line
        ld e,a
        ld d,0
        ld hl,(b6_bud)
        or a
        sbc hl,de
        ld (b6_bud),hl
        ld hl,(b6_po)           ; its line's bytes
        ld a,(b6_ll)
        or a
        jr z,k6s1
k6s0:
        add hl,de
        dec a
        jr nz,k6s0
k6s1:
        ld a,h                  ; the bank: the blob's first + offset / 8192; at 8000h + offset mod 8192
        rlca
        rlca
        rlca
        and 7
        ld c,a
        ld a,(b6_pb)
        add a,c
        ld c,a
        ld a,h
        and 01Fh
        or 080h
        ld h,a
        ld a,(b6_lw)            ; (the left facing: from its last byte back)
        cp 16
        jr c,k6s2
        add hl,de
        dec hl
k6s2:
        ld b,e
        ld a,(sh_8)
        push af
        ld a,c
        call map8
        ld c,VDP_DATA
        ld a,(b6_lw)
        cp 16
        jr nc,k6s3
        otir
        jr k6s4
k6s3:
        ld a,(hl)
        dec hl
        rrca
        rrca
        rrca
        rrca
        out (c),a
        djnz k6s3
k6s4:
        pop af
        call map8
        ld hl,b6_ll             ; its next line
        inc (hl)
        ld a,(hl)
        ld hl,b6_ph
        cp (hl)
        jr c,k6s5
        xor a
        ld (b6_ll),a
        ld hl,b6_lp
        inc (hl)
k6s5:
        ld hl,(b6_bud)
        bit 7,h
        ret nz
        ld a,h
        or l
        ret z
        jp b6l_line

b6_want:                        ; C = a home: B = what it wants; C (carry) when it holds something else and may load
        ld a,(ex_job)           ; (M6c2d) not a home the job under way still reads: steps 1-2 draw its robot's pieces
        dec a                   ; from them (M6c2c's misses with no job under way: $2A's strips loaded with the next
        cp 2                    ; pose while its job drew the last, the record saying the last)
        jr nc,k6wg1
        ld a,c                  ; (home 0 $2A's, homes 1-2 $2C's)
        or a
        jr z,k6wg0
        ld a,1
k6wg0:
        ld hl,b6_jr
        cp (hl)
        ret z                   ; (Z, NC: no load)
k6wg1:
        ld a,c
        or a
        jr nz,b6wt1
        ld a,(a6_f)             ; home 0: $2A's body
        ld hl,a6_face
        jr b6wt2
b6wt1:
        cp 1
        ld a,(c6_f)             ; home 1: $2C's body
        jr z,b6wt1a
        ld a,(c6_gf)            ; home 2: $2C's gun
b6wt1a:
        ld hl,c6_face
b6wt2:
        or a
        jr nz,b6wt3
        inc a                   ; (frame 0: 1)
b6wt3:
        bit 0,(hl)
        jr z,b6wt4
        add a,16
b6wt4:
        ld b,a
        ld a,c
        cp 1
        jr z,b6wt5
        ld a,(B6_SUS)           ; (page 3's homes: only while the dome robots out of view are not drawn, M6c2c)
        or a
        ret z
b6wt5:
        ld hl,b6_lf
        ld e,c
        ld d,0
        add hl,de
        ld a,(hl)
        cp b
        ret z
        scf
        ret

b6_piece:                       ; the piece b6_lp of home b6_lk: b6_pw, b6_ph, b6_px, b6_pl, b6_po, b6_pb
        ld a,(b6_lk)
        or a
        jr nz,b6p_c
        ld a,(b6_lp)            ; $2A's strip: b6a_st's 7 bytes (w, h, dx right, dx left, dy, its offset)
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,hl
        add hl,hl
        or a
        sbc hl,de
        ld de,b6a_st
        add hl,de
        ld a,(hl)
        srl a
        ld (b6_pw),a
        inc hl
        ld a,(hl)
        ld (b6_ph),a
        inc hl
        inc hl
        inc hl
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (b6_po),de
        ld a,B6A_BANK
        ld (b6_pb),a
        ld a,(b6_lp)            ; its place: strip i of its body's 12 at x 84 (i / 6), line 864 + 8 (i mod 6)
k6p1:
        cp 12
        jr c,k6p2
        sub 12
        jr k6p1
k6p2:
        ld c,0
        cp 6
        jr c,k6p3
        sub 6
        ld c,84
k6p3:
        add a,a
        add a,a
        add a,a
        ld l,a
        ld h,0
        ld de,B6H_AL
        add hl,de
        ld (b6_pl),hl
        ld a,c
        ld (b6_px),a
        ret
b6p_c:                          ; $2C's cell: b6c_tab's 4 bytes (the right facing's), b6c_off
        ld a,(b6_lp)
        ld l,a
        ld h,0
        add hl,hl
        push hl
        add hl,hl
        ld de,b6c_tab
        add hl,de
        ld a,(hl)
        srl a
        ld (b6_pw),a
        inc hl
        ld a,(hl)
        ld (b6_ph),a
        pop hl
        ld de,b6c_off
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld (b6_po),de
        ld a,B6C_BANK
        ld (b6_pb),a
        ld a,(b6_lk)
        cp 1
        ld hl,B6H_CL
        ld a,B6H_CX
        jr z,b6pc1
        ld hl,B6H_AL
        ld a,B6H_GX
b6pc1:
        ld (b6_pl),hl
        ld (b6_px),a
        ret

; ===== (M6c2c) the dome robots' suspension, the ring's fill and the pictures' job on the V9958 (docs/M6C_DESIGN.md 8)
; The state lives in the tile cache's table at the slots b6_hold holds (tc_ref 2: the clock never takes them, so no
; one reads their tc_tile words): slots 3-15's (B6K), 19-31's (B6L), 35-47's (B6M) and 51-63's (B6N), written from the
; spawn on. msx/ram.inc's B6_SUS and B6_RG are FAR23's and FAR28's view of it.
; - the suspension (b6_susp, msx/rbjob.inc sb_sus6): while RoboCop is on 7F and not away, a dome robot out of the rows
;   the ring holds is neither drawn nor wanted (no job: its windows are not loaded, page 3 holds $2A's body and $2C's
;   gun); from lift 2's grab (away) it is drawn as on the climb, its windows loaded before it shows;
; - the fill (b6_fill): from the boss point every column of the band into the ring, so no column job runs in the fight;
; - the job (b6_pic, then x_b6_feed's steps through ex_job): the union of a robot's box drawn and its box wanted,
;   rebuilt from tiles (map_word: the fighters' cells as drawn) into the scratch, the body's pieces from the homes
;   (LMMM TIMP: $2A's strips, $2C's body and gun), the scratch onto the ring (two copies across a page's edge);
; - the region (b6_reg, B6_RG): each robot's box for the fighters' cells (msx/rjcmeet.inc: a cell meeting it waits);
; - a picture whose box leaves the rows the ring holds is lost (b6_dinv: drawn again once back).
B6K:       equ tc_tile+6
b6_d0:     equ B6K              ; $2A's picture drawn on the ring: x (word, FFFFh none), y (word), body + 16 facing left,
b6_d1:     equ B6K+6            ;   gun (0 none; none: FFFFh, 0, 0, 0); $2C's (tools/checkframe.py reads them)
b6_w:      equ B6K+12           ; the job's picture (the same 6 bytes)
B6W_END:   equ B6K+18           ; (b6_w's end: B6_SUS follows, msx/ram.inc)
b6_jr:     equ B6K+19           ; the job's robot (0 $2A, 1 $2C)
b6_alt:    equ B6K+20           ; the robot tried first at the next pick
b6_dmg:    equ B6K+21           ; bit 0 $2A's, bit 1 $2C's picture drawn met by a column drawn since: redrawn
        if B6_SUS != B6K+18
        error "msx/boss6.asm: B6_SUS (msx/ram.inc) is not B6K + 18"
        endif
B6L:       equ tc_tile+38
b6_ux:     equ B6L              ; the job's union: world x (word, even), world y (word), width (even), lines
b6_uy:     equ B6L+2            ;   (tools/checkframe.py: not graded while the job runs)
b6_uw:     equ B6L+4
b6_uh:     equ B6L+5
b6_cc:     equ B6L+6            ; the rebuild's next cell: map column, map row
b6_cr:     equ B6L+7
b6_si:     equ B6L+8            ; the body's next piece, past its last
b6_se:     equ B6L+9
b6_cp:     equ B6L+10           ; the copy's part (0, 1)
        if B6_RG != B6L+11
        error "msx/boss6.asm: B6_RG (msx/ram.inc) is not B6L + 11"
        endif
B6M:       equ tc_tile+70       ; the job's command (R#32-R#46), then the rebuild's x and y in the union (signed), the
b6_rx:     equ B6M+15           ;   first x and its column
b6_ry:     equ B6M+16
b6_rx0:    equ B6M+17
b6_cc0:    equ B6M+18
B6N:       equ tc_tile+102      ; a box (world words: x0, y0, past x1, past y1); its robot, past its last piece; the
b6_x0:     equ B6N              ;   region's robot and place
b6_y0:     equ B6N+2
b6_x1:     equ B6N+4
b6_y1:     equ B6N+6
B6S_X:     equ 144              ; the scratch: page 2's x 144-255, lines 512-607 (the held slots' columns 9-15)
B6S_Y:     equ 512
B6S_W:     equ 112
B6S_H:     equ 96
b6_lt:     equ B6K+22           ; (M6c2e) 1: on the R800 the job's polls may start a load (once a feed call: b6_lpl)
b6_cs:     equ B6M+19           ; (M6c2e) the cage's part (b6_cage): bit 2 its block (CG2), bits 0-1 0 the cache, 1 its
b6_gx0:    equ B6M+20           ;   second part, 2 the picture; the overlap of the block's box drawn and the union: its
b6_gw:     equ B6M+22           ;   first world x (word), width, first row in the union, rows, first row in the box
b6_gu0:    equ B6M+23
b6_gn:     equ B6M+24
b6_gk:     equ B6M+25
b6_t0:     equ B6N+16           ; (M6c2e) two words for b6_cage
b6_t1:     equ B6N+18
b6_np:     equ B6N+20           ; (M6c2e, the lab's counts, words) the job's polls with the VDP busy, the loader's calls
b6_nl:     equ B6N+22           ;   in them, the feed calls (tools/m6c2e/c2e.tcl logs them)
b6_nt:     equ B6N+24
B6_RJCH:   equ 0E0FEh           ; FAR23's RJ_CH (msx/rbjob.inc: a list waiting or under way; game.far23.labels)
B6P:       equ tc_tile+134      ; (M6c3) the held slots 67-79's words: the copy's band and target, the V9938's park and hold
b6_by:     equ B6P              ; the copy's next band: its first line in the union, its lines
b6_bh:     equ B6P+1
b6_bpi:    equ B6P+2            ; 1: a page build's park asked for the job, 2: served (bp_req cleared); 0: none
b6_rvc:     equ B6P+3            ; 1: the page built's new column checked against the pictures drawn (b_state 3)
b6_rvp:    equ B6P+4            ; the robots holding the flip (bit 0 $2A, 1 $2C): redrawn onto the page built first
b6_jrv:    equ B6P+5            ; 1: the job's copy onto the page built took its new column (b_state 3-4)
b6_ggt:    equ B6P+6            ; the copy's target: 1 a page shown (bands in the blank), its page, its origin's world x,
b6_gpg:    equ B6P+7            ;   the world x it holds [b6_glo, b6_ghi)
b6_gor:    equ B6P+8
b6_glo:    equ B6P+10
b6_ghi:    equ B6P+12
B6P_END:   equ B6P+14           ; (b6_ghi's end: B6_KQ follows, msx/ram.inc)
b6_kw:     equ B6P+15           ; (M6c3b) 1: k6_band's band is onto lines shown, armed for the VBL (m6c_arm)
B6_KT:     equ 1100             ; (M6c3b) us from the VBL's issue (cmd_kick) to the beam at display line 0: the probe saw the issue
                                ;   23-28 lines after the VBL's interrupt (the routine's work before it), 50 before line 0
        if B6_KQ != B6P+14
        error "msx/boss6.asm: B6_KQ (msx/ram.inc) is not B6P + 14"
        endif

b6_init6:                       ; (the spawn, after b6_hold) nothing drawn, no suspension yet, no region
        ld hl,b6_d0
        call k6_none
        ld hl,b6_d1
        call k6_none
        xor a
        ld (B6_SUS),a
        ld (b6_alt),a
        ld (b6_dmg),a
        ld (B6_RG+5),a
        ld (B6_RG+11),a
        ld (b6_bpi),a           ; (M6c3) no park, no reveal checked or holding, no copy onto a page built
        ld (b6_rvc),a
        ld (b6_rvp),a
        ld (b6_jrv),a
        ld (b6_kw),a            ; (M6c3b) no band armed
        ld (B6_KQ),a
        ret
k6_none:                        ; HL -> a picture's record: none
        ld (hl),0FFh
        inc hl
        ld (hl),0FFh
        inc hl
        xor a
        ld b,4
k6o1:
        ld (hl),a
        inc hl
        djnz k6o1
        ret

b6_susp:                        ; B6_SUS: 1 while not away, no dome robot drawn in the rows held and no list waiting or
        ld a,(b6_aw)            ; under way; 0 once away and the job ended (the dome robots drawn as on the climb, their
        or a                    ; windows loaded first)
        jr nz,k6u1
        ld a,(B6_SUS)
        or a
        ret nz
        call b6_dome
        ret nz
        ld a,(B6_RJCH)
        or a
        ret nz
        ld a,(ED_PH+6)          ; (ed_job)
        cp RB_JOB
        ret z
        ld a,1
        ld (B6_SUS),a
        ret
k6u1:
        ld a,(ex_job)
        or a
        ret nz
        ld (B6_SUS),a
        ret

b6_fill:                        ; (V9958, from the boss point until done) the ring's missing columns, one at a time
        ld a,(is9958)
        or a
        ret z
        ld a,(cj_row)
        cp CJ_END
        jr nc,k6i0
        ld a,(ED_PH)            ; (a column being drawn, the fill's or the camera's: from the spawn on, each picture
        cp 2                    ; drawn that it meets is redrawn after it)
        ret nz
        ld a,(cj_col)
        jp b6_fdmg
k6i0:
        ld a,(b6_aw)            ; (not while away: the rows' jobs have the ring; not while a job runs)
        or a
        ret nz
        ld a,(ex_job)
        or a
        ret nz
        ld a,(st_cols)
        dec a
        ld hl,col_hi
        cp (hl)
        jr z,k6i1
        ld a,(hl)
        inc a
        ld (hl),a
        jr k6i2
k6i1:
        ld hl,col_lo
        ld a,(hl)
        or a
        ret z
        dec a
        ld (hl),a
k6i2:
        push af
        call v58_target
        pop af
        jp col_start
b6_fdmg:                        ; A = a column being drawn: each robot whose picture drawn meets it damaged (b6_dmg)
        push ix
        ld (B6N+13),a
        xor a
        call k6m1
        ld a,1
        call k6m1
        pop ix
        ret
k6m1:
        ld (B6N+10),a
        call b6_drec
        push hl
        pop ix
        call b6_bnew
        ld a,(B6N+10)
        call b6_badd
        ld hl,(b6_x1)
        ld a,h
        or l
        ret z
        ld a,(B6N+13)
        call k6_x16             ; the column's first world x
        ex de,hl
        ld hl,(b6_x1)
        or a
        sbc hl,de
        ret c
        ret z
        ld hl,16
        add hl,de
        ld de,(b6_x0)
        or a
        sbc hl,de
        ret c
        ret z
        ld a,(B6N+10)
        inc a
        ld hl,b6_dmg
        or (hl)
        ld (hl),a
        ret
b6_full:                        ; Z when the ring holds every column of the band
        ld a,(col_lo)
        or a
        ret nz
        ld a,(st_cols)
        dec a
        ld hl,col_hi
        cp (hl)
        ret

; --- the pieces of a picture (IX -> its record: x, y, body + 16 facing left, gun)
b6_npc:                         ; A = its robot: B = its first piece, C = past its last
        or a
        jr nz,k6n5
        ld a,(ix+4)             ; $2A: its body's strips (b6a_sb)
        and 15
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,b6a_sb
        add hl,de
        ld b,(hl)
        inc hl
        ld a,(hl)
        add a,b
        ld c,a
        ret
k6n5:
        ld bc,1                 ; $2C: its body, then its gun if any
        ld a,(ix+5)
        or a
        ret z
        inc c
        ret
b6_pc:                          ; A = its robot, E = a piece: HL = its top left's world x, DE = its world y, B = its width,
        or a                    ; C = its lines; its home's place as B6M's SX and SY
        jr nz,k6c0
        ld a,e                  ; $2A's strip E: its home x 84 (i / 6), line 864 + 8 (i mod 6), i = E mod 12
k6c1:
        cp 12
        jr c,k6c2
        sub 12
        jr k6c1
k6c2:
        ld c,0
        cp 6
        jr c,k6c3
        sub 6
        ld c,84
k6c3:
        add a,a
        add a,a
        add a,a
        ld l,a
        ld h,0
        push de
        ld de,B6H_AL
        add hl,de
        pop de
        ld (B6M+2),hl
        ld a,c
        ld (B6M),a
        xor a
        ld (B6M+1),a
        ld l,e                  ; b6a_st + 7 E: w, h, dx right, dx left, dy
        ld h,0
        ld d,h
        push hl
        add hl,hl
        add hl,hl
        add hl,hl
        pop de
        or a
        sbc hl,de
        ld de,b6a_st
        add hl,de
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        bit 4,(ix+4)
        jr z,k6c4
        ld e,(hl)
k6c4:
        inc hl
        ld d,(hl)
        jr b6_at
k6c0:
        ld a,e
        or a
        jr nz,k6c5
        ld a,(ix+4)             ; $2C's body: cell (body - 1) + 11 facing, home 1
        ld c,a
        and 15
        dec a
        bit 4,c
        jr z,k6c6
        add a,11
k6c6:
        ld hl,B6H_CL
        ld (B6M+2),hl
        ld e,B6H_CX
        call k6c_tab
        jr b6_at
k6c5:
        ld a,(ix+4)             ; $2C's gun: at its anchor (c6_gun_at by the body, dx mirrored facing left), cell
        and 15                  ; 8 + gun + 11 facing, home 2
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,c6_gun_at
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        bit 4,(ix+4)
        jr z,k6c7
        ld a,e
        neg
        ld e,a
k6c7:
        call b6_at              ; HL, DE = the anchor
        push de
        push hl
        ld a,(ix+5)
        add a,7
        bit 4,(ix+4)
        jr z,k6c8
        add a,11
k6c8:
        ld hl,B6H_AL
        ld (B6M+2),hl
        ld e,B6H_GX
        call k6c_tab            ; B = w, C = h, E = dx, D = dy
        pop hl
        ld a,e
        push de
        call b6_sx              ; HL = the anchor's x + dx
        pop af                  ; (A = dy)
        ex (sp),hl
        call b6_sx              ; HL = the anchor's y + dy
        ex de,hl
        pop hl
        ret
k6c_tab:                        ; A = a cell of b6c_tab (11 a facing), E = its home's x (SX): B = w, C = h, E = dx, D = dy
        push af
        ld a,e
        ld (B6M),a
        xor a
        ld (B6M+1),a
        pop af
        add a,a
        add a,a
        ld l,a
        ld h,0
        ld de,b6c_tab
        add hl,de
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        ret
b6_at:                          ; IX -> a record, E = dx, D = dy (signed): HL = its x + dx, DE = its y + dy (BC kept)
        push de
        ld l,(ix+2)
        ld h,(ix+3)
        ld a,d
        call b6_sx
        ex (sp),hl
        ld a,l
        ld l,(ix+0)
        ld h,(ix+1)
        call b6_sx
        pop de
        ret
b6_sx:                          ; HL + A (signed; DE spent)
        ld e,a
        add a,a
        sbc a,a
        ld d,a
        add hl,de
        ret

; --- boxes (world words, unsigned: the band's x 256-767)
b6_bnew:                        ; the box empty (past x1 0)
        ld hl,0FFFFh
        ld (b6_x0),hl
        ld (b6_y0),hl
        inc hl
        ld (b6_x1),hl
        ld (b6_y1),hl
        ret
b6_badd:                        ; IX -> a picture's record (none: nothing), A = its robot: its pieces' boxes into the box
        ld c,a
        ld a,(ix+0)
        and (ix+1)
        inc a
        ret z
        ld a,c
        ld (B6N+8),a
        call b6_npc
        ld a,c
        ld (B6N+9),a
k6b1:
        ld a,b
        ld hl,B6N+9
        cp (hl)
        ret nc
        push bc
        ld e,b
        ld a,(B6N+8)
        call b6_pc
        call b6_bmm
        pop bc
        inc b
        jr k6b1
b6_bmm:                         ; HL, DE = a piece's top left, B, C = its size: into the box
        push de
        push hl
        ld de,(b6_x0)
        call b6_umin
        ld (b6_x0),hl
        pop hl
        ld e,b
        ld d,0
        add hl,de
        ld de,(b6_x1)
        call b6_umax
        ld (b6_x1),hl
        pop hl
        push hl
        ld de,(b6_y0)
        call b6_umin
        ld (b6_y0),hl
        pop hl
        ld e,c
        ld d,0
        add hl,de
        ld de,(b6_y1)
        call b6_umax
        ld (b6_y1),hl
        ret
b6_umin:                        ; HL = min(HL, DE), unsigned
        or a
        sbc hl,de
        add hl,de
        ret c
        ex de,hl
        ret
b6_umax:                        ; HL = max(HL, DE), unsigned
        or a
        sbc hl,de
        add hl,de
        ret nc
        ex de,hl
        ret
b6_usz:                         ; the box as the union (x0 and past x1 even); CY when it does not fit the scratch
        ld hl,(b6_x0)
        res 0,l
        ld (b6_ux),hl
        ex de,hl
        ld hl,(b6_x1)
        inc hl
        res 0,l
        or a
        sbc hl,de
        ld a,h
        or a
        scf
        ret nz
        ld a,l
        ld (b6_uw),a
        cp B6S_W+1
        ccf
        ret c
        ld hl,(b6_y0)
        ld (b6_uy),hl
        ex de,hl
        ld hl,(b6_y1)
        or a
        sbc hl,de
        ld a,h
        or a
        scf
        ret nz
        ld a,l
        ld (b6_uh),a
        cp B6S_H+1
        ccf
        ret
b6_drec:                        ; A = a robot: HL -> its picture drawn
        ld hl,b6_d0
        or a
        ret z
        ld hl,b6_d1
        ret
k6_x16:                         ; HL = 16 A + 256 (a map row's world line)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        inc h
        ret
k6_d16:                         ; A = HL / 16 (HL < 4096)
        ld a,l
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra
        ret

; --- the pictures wanted, the job's start
b6_wrec:                        ; b6_jr's picture wanted into b6_w (none once gone)
        ld hl,b6_w
        call k6_none
        ld ix,B6O
        ld a,(b6_jr)
        or a
        jr z,k6q0
        ld ix,C6O
k6q0:
        ld a,(ix+14)            ; (its death script's FFh: gone)
        inc a
        ret z
        ld l,(ix+0)
        ld h,(ix+1)
        ld (b6_w),hl
        ld l,(ix+2)
        ld h,(ix+3)
        ld (b6_w+2),hl
        ld a,(ix+4)
        or a
        jr nz,k6q2
        inc a
k6q2:
        bit 0,(ix+5)
        jr z,k6q3
        add a,16
k6q3:
        ld (b6_w+4),a
        ld a,(b6_jr)
        or a
        ret z
        ld a,(c6_gf)
        ld (b6_w+5),a
        ret
b6_ready:                       ; CY when the homes hold b6_w's pictures (none: CY)
        ld a,(b6_w)
        ld hl,b6_w+1
        and (hl)
        inc a
        scf
        ret z
        ld a,(b6_w+4)
        ld b,a
        ld a,(b6_jr)
        or a
        ld a,(b6_lf)            ; ($2A: home 0)
        jr z,k6r1
        ld a,(b6_w+5)           ; ($2C: its gun in home 2, + 16 facing left; its body in home 1)
        or a
        jr z,k6r2
        bit 4,b
        jr z,k6r3
        add a,16
k6r3:
        ld hl,b6_lf+2
        cp (hl)
        jr nz,k6r_no
k6r2:
        ld a,(b6_lf+1)
k6r1:
        cp b
        jr nz,k6r_no
        scf
        ret
k6r_no:
        or a
        ret
b6_pic:                         ; a job when a robot's picture wanted differs from the one drawn and its homes hold it
        ld a,(ex_job)           ; (the robots tried by turns), once the ring holds the band, never while away
        or a
        ret nz
        ld a,(ED_PH+6)          ; (M6c2e) never while a cage's job runs (ed_job 72-78): its steps read the ring and its
        sub LV_JOB              ;   cache, which b6_cage writes (msx/cagevdp.asm x_cg_tick waits for ours in turn)
        cp 7
        ccf
        ret nc
        ld a,(b6_aw)
        or a
        ret nz
        ld a,(is9958)           ; (M6c3) the V9958: once the ring holds the band, no column being drawn; the V9938: a
        or a                    ;   page build under way parks for the job (b6_park)
        jr z,m6pv
        call b6_full
        ret nz
        ld a,(cj_row)
        cp CJ_END
        ret c
m6pv:
        ld hl,b6_alt
        ld a,(hl)
        xor 1
        ld (hl),a
        call b6_try
        ret c
        ld a,(b6_alt)
        xor 1
b6_try:                         ; A = a robot: CY when its job starts
        ld (b6_jr),a
        call b6_wrec
        ld a,(b6_jr)
        call b6_drec
        ld de,b6_w
        ld b,6
k6t1:
        ld a,(de)
        cp (hl)
        jr nz,k6t2
        inc hl
        inc de
        djnz k6t1
        ld a,(b6_jr)            ; (the same picture: redrawn only if a column met it)
        inc a
        ld hl,b6_dmg
        and (hl)
        ret z
k6t2:
        call b6_ready
        ret nc
        call k6t_box            ; the union of the drawn and the wanted boxes
        call b6_usz
        jr nc,k6t3
        ld hl,b6_w              ; (over the scratch: the drawn picture taken off first, the wanted one at the next pick)
        call k6_none
        call k6t_box
        call b6_usz
        ccf
        ret nc
k6t3:
        ld hl,(b6_ux)           ; the rebuild's first cell
        ld de,-256
        add hl,de
        ld a,l
        and 15
        neg
        ld (b6_rx0),a
        ld (b6_rx),a
        call k6_d16
        ld (b6_cc0),a
        ld (b6_cc),a
        ld hl,(b6_uy)
        ld de,-256
        add hl,de
        ld a,l
        and 15
        neg
        ld (b6_ry),a
        call k6_d16
        ld (b6_cr),a
        xor a                   ; its pieces (none: none); (M6c2e) the cage's part from its first block
        ld (b6_si),a
        ld (b6_se),a
        ld (b6_cs),a
        ld a,(b6_w)
        ld hl,b6_w+1
        and (hl)
        inc a
        jr z,k6t4
        ld ix,b6_w
        ld a,(b6_jr)
        call b6_npc
        ld a,b
        ld (b6_si),a
        ld a,c
        ld (b6_se),a
k6t4:
        ld a,(b6_jr)
        inc a
        cpl
        ld hl,b6_dmg
        and (hl)
        ld (hl),a
        xor a                   ; (M6c3) no copy onto a page built yet
        ld (b6_jrv),a
        ld a,1
        ld (ex_job),a
        scf
        ret
k6t_box:                        ; the box of b6_jr's picture drawn and b6_w's
        call b6_bnew
        ld a,(b6_jr)
        call b6_drec
        push hl
        pop ix
        ld a,(b6_jr)
        call b6_badd
        ld ix,b6_w
        ld a,(b6_jr)
        jp b6_badd

b6_dinv:                        ; a picture drawn whose box is not wholly in the rows the ring holds is lost (none)
        ld a,(ex_job)
        or a
        ret nz
        xor a
        call k6d1
        ld a,1
k6d1:
        push af
        call b6_drec
        push hl
        pop ix
        call b6_bnew
        pop af
        call b6_badd
        ld hl,(b6_x1)
        ld a,h
        or l
        ret z
        ld a,(dr0)
        call k6_x16
        ex de,hl
        ld hl,(b6_y0)
        or a
        sbc hl,de
        jr c,k6d_lost
        ld a,(dr1)
        inc a
        call k6_x16
        ld de,(b6_y1)
        or a
        sbc hl,de
        ret nc
k6d_lost:
        push ix
        pop hl
        jp k6_none

b6_reg:                         ; B6_RG: each robot's box for the fighters' cells (msx/rjcmeet.inc rjc_b6): its job's
        xor a                   ; union while it runs, else its picture drawn's box
        call k6g1
        ld a,1
k6g1:
        ld (B6N+10),a
        ld hl,B6_RG
        or a
        jr z,k6g2
        ld hl,B6_RG+6
k6g2:
        ld (B6N+11),hl
        ld b,a
        ld a,(ex_job)
        or a
        jr z,k6g3
        ld a,(b6_jr)
        cp b
        jr nz,k6g3
        ld hl,(b6_ux)
        ld (b6_x0),hl
        ld a,(b6_uw)
        call k6_add
        ld (b6_x1),hl
        ld hl,(b6_uy)
        ld (b6_y0),hl
        ld a,(b6_uh)
        call k6_add
        ld (b6_y1),hl
        jr k6g4
k6g3:
        ld a,b
        call b6_drec
        push hl
        pop ix
        call b6_bnew
        ld a,(B6N+10)
        call b6_badd
k6g4:
        ld hl,(B6N+11)
        ld de,(b6_x1)
        ld a,d
        or e
        jr nz,k6g5
        ld de,5
        add hl,de
        ld (hl),a
        ret
k6g5:
        ld de,(b6_x0)
        push hl
        ld hl,-256
        add hl,de
        ex de,hl
        pop hl
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld a,(b6_y0)            ; (its page line: the world line mod 256)
        ld (hl),a
        inc hl
        push hl
        ld hl,(b6_x1)
        ld de,(b6_x0)
        or a
        sbc hl,de
        call k6_cap
        pop hl
        ld (hl),a
        inc hl
        push hl
        ld hl,(b6_y1)
        ld de,(b6_y0)
        or a
        sbc hl,de
        call k6_cap
        pop hl
        ld (hl),a
        inc hl
        ld (hl),1
        ret
k6_cap:                         ; A = min(HL, 255)
        ld a,h
        or a
        ld a,l
        ret z
        ld a,255
        ret
k6_add:                         ; HL + A
        add a,l
        ld l,a
        ret nc
        inc h
        ret

; --- the job's steps (msx/ed209.asm x_ed_feed through j_vb_feed, the VDP idle; A = ex_job)
x_b6_feed:                      ; (M6c2d) a cell (step 1) or a piece (step 2) issued, its end waited for and the next
        ld c,a                  ; (M6c2e) on the R800 the polls may start one load; the lab's count of the feed calls.
        ld a,(ED_PH)            ;   Only from the spawn on (ED_PH 2): before it these words are the tile cache's, and
        cp 2                    ;   x_ed_feed calls here at every feed, ex_job 0 too (m6check's chain: map 6's F5
        ld a,c                  ;   did not end the map on the HB-F1XDJ while they were written from the climb on)
        jr nz,k6xf0
        ld hl,b6_lt
        ld (hl),1
        ld hl,(b6_nt)
        inc hl
        ld (b6_nt),hl
        ld a,(b6_bpi)           ; (M6c3) the park asked for: served now (the VDP idle), the request cleared
        dec a
        jr nz,m6xf1
        ld (bp_req),a
        ld a,2
        ld (b6_bpi),a
m6xf1:
        ld a,c
k6xf0:
        ld b,B6_CHAIN           ; step taken, up to B6_CHAIN commands a call (the 16 x 16 cells about 0.7 ms each, a
k6xa:                           ; strip about 0.5-1 ms: feed_one's way on the V9938); the copy (3) and the end (4)
        push bc                 ; one a call, as before (M6c2c: one command a call, a job 7-12 ticks)
        call k6x_step
        pop bc
        ld a,(ex_job)
        dec a
        cp 2
        ret nc
        dec b
        ret z
        ld c,B6_POLL            ; (a command still running after B6_POLL polls, about 1.5 ms on the Z80, a big piece:
k6xb:                           ; the next call goes on, so the CPU never waits long)
        push bc
        call vdp_busy
        pop bc
        rrca
        jr nc,k6xc
        push bc                 ; (M6c2e) the VDP busy with the job's command: a line of the loads meanwhile, so the
        call b6_lpl             ;   CPU's wait does the loader's work (the loads' bytes are the same; the tick's
        pop bc                  ;   loader b6_ldr finds less left)
        dec c
        jr nz,k6xb
        ret
k6xc:
        ld a,(ex_job)
        jr k6xa
k6x_step:                       ; A = ex_job: its step
        dec a
        jr z,b6f_cell
        dec a
        jp z,b6f_pc
        dec a
        jp z,b6f_cp
        dec a
        ret nz
        ld (ex_job),a           ; 4: the copy ended, the VDP idle: the picture drawn
        ld a,(b6_jr)
        call b6_drec
        ex de,hl
        ld hl,b6_w
        ld bc,6
        ldir
        jp b6_jend
b6f_cell:                       ; 1: the rebuild: the cell (b6_cc, b6_cr)'s part in the union, its tile's slot into the
        ld a,(b6_cc)            ; scratch (HMMM); a cell outside the map's columns skipped (that part is never copied)
        ld hl,st_cols
        cp (hl)
        jr c,k6f_in
        call k6f_adv
        jr c,b6f_cell
        jp b6f_pc
k6f_in:
        add a,a
        ld c,a
        ld b,0
        jr nc,k6f0
        inc b
k6f0:
        ld a,(b6_cr)
        call map_word
        ld a,d
        and 1
        ld d,a
        call tc_get             ; A = its slot
        ld c,a
        ld a,(b6_rx)            ; x: its part [max(rx, 0), min(rx + 16, uw)) of the union
        ld b,a
        bit 7,a
        jr z,k6f1
        xor a
k6f1:
        ld e,a
        add a,B6S_X
        ld (B6M+4),a            ; DX
        ld a,e
        sub b
        ld d,a
        ld a,c
        and 15
        rlca
        rlca
        rlca
        rlca
        add a,d
        ld (B6M),a              ; SX
        ld a,b
        add a,16
        ld hl,b6_uw
        cp (hl)
        jr c,k6f2
        ld a,(hl)
k6f2:
        sub e
        ld (B6M+8),a            ; NX
        ld a,(b6_ry)            ; y: [max(ry, 0), min(ry + 16, uh))
        ld b,a
        bit 7,a
        jr z,k6f3
        xor a
k6f3:
        push af
        ld l,a
        ld h,0
        ld de,B6S_Y
        add hl,de
        ld (B6M+6),hl           ; DY
        pop af
        push af
        sub b
        ld e,a
        ld a,c
        and 0F0h
        add a,e
        ld l,a
        ld h,2
        ld (B6M+2),hl           ; SY: 512 + 16 (slot / 16) + its part's first line
        ld a,b
        add a,16
        ld hl,b6_uh
        cp (hl)
        jr c,k6f4
        ld a,(hl)
k6f4:
        pop de
        sub d
        ld (B6M+10),a           ; NY
        ld a,0D0h               ; HMMM
        call b6_go
k6f_adv:                        ; the next cell: CY while the rebuild goes on
        ld hl,b6_rx
        ld a,(hl)
        add a,16
        ld (hl),a
        ld hl,b6_cc
        inc (hl)
        ld hl,b6_uw
        cp (hl)
        ret c
        ld a,(b6_rx0)
        ld (b6_rx),a
        ld a,(b6_cc0)
        ld (b6_cc),a
        ld hl,b6_ry
        ld a,(hl)
        add a,16
        ld (hl),a
        ld hl,b6_cr
        inc (hl)
        ld hl,b6_uh
        cp (hl)
        ret c
        ld a,2                  ; (the rebuild done: the body's pieces next)
        ld (ex_job),a
        or a
        ret
b6f_pc:                         ; 2: the body's pieces from their homes into the scratch (LMMM, TIMP)
        push ix
        ld ix,b6_w
        ld a,(b6_si)
        ld hl,b6_se
        cp (hl)
        jr nc,k6j9
        inc a
        ld (b6_si),a
        dec a
        ld e,a
        ld a,(b6_jr)
        call b6_pc
        push de
        ld de,(b6_ux)
        or a
        sbc hl,de
        ld a,l
        add a,B6S_X
        ld (B6M+4),a            ; DX
        pop hl
        ld de,(b6_uy)
        or a
        sbc hl,de
        ld de,B6S_Y
        add hl,de
        ld (B6M+6),hl           ; DY
        ld a,b
        ld (B6M+8),a            ; NX
        ld a,c
        ld (B6M+10),a           ; NY
        pop ix
        ld a,098h               ; LMMM, TIMP
        jp b6_go
k6j9:
        pop ix
        call b6_cage            ; (M6c2e) then the cage in front of the robot (NC: a command issued)
        ret nc
        ld a,3                  ; (the copy now)
        ld (ex_job),a
        xor a
        ld (b6_cp),a
        ld (b6_by),a
b6f_cp:                         ; 3: (M6c3) the scratch onto the pages: each target's part of the union (k6_tgt, k6_cut) in
        xor a                   ;   bands (k6_band), a command a call; none left: the end next. (M6c3b) Called with the
        ld (B6_KQ),a            ;   VDP idle: an armed band was issued and is done
        ld a,(b6_cp)
        cp 2
        jr nc,m6c_end
        call k6_tgt
        jr nc,m6c_nx
        call k6_cut
        jr nc,m6c_nx
        call k6_band
        ret nc
        ld hl,b6_by
        ld a,(B6M+10)
        add a,(hl)
        ld (hl),a
        ld hl,b6_uh
        cp (hl)
        jr c,m6c_go
        ld hl,b6_cp
        inc (hl)
        xor a
        ld (b6_by),a
m6c_go:
        ld a,(b6_ggt)
        or a
        ld a,0D0h               ; HMMM
        jr z,b6_go
        ld a,(b6_kw)            ; (M6c3b) a band onto a page shown with lines shown: armed for the VBL's cmd_kick; its
        or a                    ;   lines not shown: at once
        ld a,0D0h
        jr z,b6_go
m6c_arm:                        ; (M6c3b) the band kept as the command to issue again (last_cmd, cmd_redo) with the queue
        call b6_pre             ;   shut (cmd_gate: vdp_busy busy for every caller, so none issues meanwhile); the VBL
        ld a,(pv_due)           ;   opens it and its cmd_kick issues the band, the beam below every line of the play
        and 010h                ;   field (msx/vdp.asm). cmd_bh = NY: band_grow keeps it whole. The projectiles' repair
        call nz,pv_fix_w        ;   first, as vdp_cmd_go does. (M6c3b's first build issued it from the VBL's routine:
        ld de,last_cmd          ;   a caller between vdp_busy's idle and its issue then met it, and a band was lost)
        ld bc,15
        ldir
        ld a,(B6M+10)
        ld (cmd_bh),a
        ld a,1
        di
        ld (cmd_redo),a
        ld (cmd_gate),a
        ld (B6_KQ),a
        ei
        ret
m6c_nx:
        ld hl,b6_cp
        inc (hl)
        xor a
        ld (b6_by),a
        jr b6f_cp
m6c_end:
        ld a,4                  ; (the end next, the VDP idle again)
        ld (ex_job),a
        ret
b6_go:                          ; A = the command: B6M's SX, DX, NX, NY (bytes) and SY, DY (words) set: issued
        call b6_pre
        jp vdp_cmd_go
b6_pre:                         ; (M6c3b) A = the command into B6M, the high bytes 0; HL = B6M
        ld (B6M+14),a
        xor a
        ld (B6M+1),a
        ld (B6M+5),a
        ld (B6M+9),a
        ld (B6M+11),a
        ld (B6M+12),a
        ld (B6M+13),a
        ld hl,B6M
        ret

; --- (M6c3) the copy's targets and bands; the V9938's park, reveal and flip hold
; The targets (b6_cp): the V9958's ring, pages 0 and 1 (both shown); the V9938's page shown, then the page being built
; (b_state 2-4: the build's copy made), last, so that a build begun during the job's bands takes the whole picture. A
; band onto a page shown is issued only in the vertical blank (S#2's VR), the beam below every band, with so few lines
; that it ends before the beam comes back to its first line (its display line L: L x 64 us - 450 us at 48 us a line and
; 8.5 us a byte, over the probe's 7.0 us a byte on the Expert, 8.3 at its 90th percentile) and, on the V9938, no more than band_cut's band (msx/vdp.asm: one command, never
; stopped at the split). A page built is not shown: its copy in one command (band_cut's bands). In b_state 2 its new
; column is left out (the build's cells draw it later); a parked build's bands to come carry the union's lines.
k6_tgt:                         ; A = the target: CY with its world x range [b6_glo, b6_ghi), its origin's world x
        ld b,a                  ;   (b6_gor), page (b6_gpg) and band rule (b6_ggt); NC: none
        ld a,(is9958)
        or a
        jr z,m6g38
        ld a,b
        ld (b6_gpg),a
        inc a
        ld h,a
        ld l,0
        ld a,1
m6g_set:                        ; HL = the origin's world x and the range's first, A = the band rule
        ld (b6_ggt),a
        ld (b6_gor),hl
        ld (b6_glo),hl
        inc h
        ld (b6_ghi),hl
        scf
        ret
m6g38:
        ld a,b
        or a
        ld hl,(d_base)
        ld a,(d_page)
        jr nz,m6g_bt
        ld (b6_gpg),a
        inc h
        ld a,1
        jr m6g_set
m6g_bt:
        xor 1
        ld (b6_gpg),a
        ld a,(b_state)
        cp 2
        ccf
        ret nc                  ; (none being built)
        jr nz,m6g_all           ; (3-4: its new column drawn)
        ld a,(bp_pk)
        or a
        jr z,m6g_cut
        ld a,(bp_sv+6)          ; (parked: the next band's first line; the union's lines all at it or below: none)
        ld hl,bp_sv+10
        add a,(hl)
        ld b,a
        ld a,(b6_uy)
        cp b
        ret nc
m6g_cut:
        ld hl,(b_base)
        inc h
        ld (b6_gor),hl
        ld a,(b_dir)
        dec a
        jr z,m6g_r
        ld de,16                ; (leftwards: the new column at the page's x 0)
        add hl,de
        ld (b6_glo),hl
        ld hl,(b6_gor)
        inc h
        jr m6g_hi
m6g_r:
        ld (b6_glo),hl
        ld de,240
        add hl,de
m6g_hi:
        ld (b6_ghi),hl
        xor a
        ld (b6_ggt),a
        scf
        ret
m6g_all:
        ld a,1
        ld (b6_jrv),a
        ld hl,(b_base)
        inc h
        xor a
        jr m6g_set
k6_cut:                         ; the union's world x [b6_ux, + b6_uw) within [b6_glo, b6_ghi): CY with B6M's SX, DX, NX
        ld hl,(b6_ux)
        ld de,(b6_glo)
        call b6_umax
        push hl
        ld hl,(b6_ux)
        ld a,(b6_uw)
        call k6_add
        ld de,(b6_ghi)
        call b6_umin
        pop de
        or a
        sbc hl,de
        jr c,m6u_no
        jr z,m6u_no
        ld a,l
        ld (B6M+8),a            ; NX
        ld hl,(b6_gor)
        ex de,hl
        push hl
        or a
        sbc hl,de
        ld a,l
        ld (B6M+4),a            ; DX
        pop hl
        ld de,(b6_ux)
        or a
        sbc hl,de
        ld a,l
        add a,B6S_X
        ld (B6M),a              ; SX
        scf
        ret
m6u_no:
        or a
        ret
k6_band:                        ; the band from b6_by: CY with B6M's SY, DY, NY. (M6c3b) b6_kw 1: onto lines shown, sized
        xor a                   ;   for the VBL's issue (m6c_arm); before, a poll of VR issued it, one band
        ld (b6_kw),a            ;   every 60-80 ms
        ld hl,b6_by
        ld a,(b6_uh)
        sub (hl)
        ld c,a                  ; (the lines left)
        ld a,(b6_uy)
        add a,(hl)
        neg                     ; (none past the ring's line 255)
        jr z,m6b1
        cp c
        jr nc,m6b1
        ld c,a
m6b1:
        ld a,32
        cp c
        jr nc,m6b2
        ld c,a
m6b2:
        ld a,(b6_ggt)
        or a
        jr z,m6b_set
        ld a,(cur_r23)
        ld b,a
        ld a,(b6_uy)
        add a,(hl)
        sub b                   ; (its display line)
        cp PLAY_H
        jr c,m6b_sh
        neg                     ; (not shown: the lines before the display's line 0)
        cp c
        jr nc,m6b_set
        ld c,a
        jr m6b_set
m6b_sh:
        cp 190                  ; (M6c3b: the V9938's split, at display line 197, stops a command: no band timed past
        jr c,m6b_s0             ;   line 190)
        ld a,190
m6b_s0:
        ld d,a
        ld a,c
        ld (b6_bh),a
        ld a,(B6M+8)            ; (a line's cost: 3 NX + NX / 4 + 40 us; M6c3b's probe, the bands issued at the VBL:
        ld c,a                  ;   5.7 us a byte, 5.9 at the 90th percentile, on the Expert and the HB-F1XDJ)
        ld b,0
        ld h,b
        ld l,c
        add hl,hl
        add hl,bc
        srl c
        srl c
        add hl,bc
        ld c,40
        add hl,bc
        push hl
        ld l,d
        ld h,b
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,B6_KT             ; (the time from the VBL's issue to the beam at L)
        add hl,bc
        pop de
        ld b,0
m6b_hl:
        or a
        sbc hl,de
        jr c,m6b_h1
        inc b
        ld a,(b6_bh)
        cp b
        jr nz,m6b_hl
m6b_h1:
        ld a,b
        or a
        jr nz,m6b_h2
        inc a
m6b_h2:
        ld c,a
        ld a,1
        ld (b6_kw),a
m6b_set:                        ; C = its lines
        ld a,c
        ld (B6M+10),a           ; NY
        ld (b6_bh),a
        ld hl,b6_by
        ld a,(b6_uy)
        add a,(hl)
        ld (B6M+6),a            ; DY: its ring line, on page b6_gpg
        ld a,(b6_gpg)
        ld (B6M+7),a
        ld l,(hl)
        ld h,0
        ld de,B6S_Y
        add hl,de
        ld (B6M+2),hl           ; SY
        scf
        ret
b6_vr:                          ; NZ in the vertical blank (S#2's VR; R#15 left at 2: msx/cagevdp.asm cgb_vr)
        ld a,2
        di
        out (VDP_CTRL),a
        ld a,08Fh
        out (VDP_CTRL),a
        in a,(VDP_CTRL)
        ei
        and 40h
        ret
b6_park:                        ; (V9938) a job under way while a page is being built: the build parked at its next band's
        ld a,(is9958)           ;   end (msx/vdp.asm vb_park), the job fed before the build's column (msx/scroll.asm
        or a                    ;   feed_step: bp_in), the build going on at the job's end (b6_jend); its bands to come
        ret nz                  ;   carry the new picture, those made get it from the copy onto the page built
        ld a,(ex_job)
        or a
        ret z
        ld a,(b_state)
        cp 2
        ret nz
        ld a,(b6_bpi)
        or a
        ret nz
        inc a
        ld (b6_bpi),a
        ld (bp_req),a
        ld (bp_in),a
        ret
b6_jend:                        ; (the job's end) a build parked for it goes on (msx/bikevdp.asm bp_out); its copy onto the
        ld a,(b6_bpi)           ;   page built took the new column: that robot's damage and flip hold end
        or a
        jr z,m6e1
        xor a
        ld (b6_bpi),a
        ld a,FAR5_BANK
        ld hl,bp_out5
        call fx_far
m6e1:
        ld a,(b6_jrv)
        or a
        ret z
        ld a,(b6_jr)
        inc a
        cpl
        ld b,a
        ld hl,b6_dmg
        and (hl)
        ld (hl),a
        ld hl,b6_rvp
        ld a,b
        and (hl)
        ld (hl),a
        ret nz
        ld hl,b_state
        ld a,(hl)
        cp 4
        ret nz
        dec (hl)
        ret
x_b6_rv:                        ; (V9938, ED_PH 2: msx/scroll.asm camv_rdy_w, before each tick's camera step) a page built
        ld a,(b6_aw)            ;   (b_state 3) is held from the flip (b_state 4: msx/vscroll_far.asm cxa_fl waits and cvr_go
        or a                    ;   holds the tick) while a robot's picture drawn meets its new column (the build drew tiles
        jr z,m6r0               ;   there) or a job runs whose copy onto it is to come; held, the pictures' work goes on
        ld hl,b_state           ;   here. Away: no job, no hold
        ld a,(hl)
        cp 4
        ret nz
        dec (hl)
        ret
m6r0:
        ld a,(b_state)
        cp 3
        jr nc,m6r3
        xor a
        ld (b6_rvc),a
        ld (b6_rvp),a
        ret
m6r3:
        jr nz,m6r_go
        ld a,(b6_rvc)
        or a
        jr nz,m6r_j
        inc a
        ld (b6_rvc),a
        ld hl,(b_base)          ; (the new column: b_base / 16, + 15 built rightwards)
        call k6_d16
        ld b,a
        ld a,(b_dir)
        dec a
        ld a,b
        jr nz,m6r5
        add a,15
m6r5:
        ld hl,b6_dmg
        ld c,(hl)
        ld (hl),0
        push bc
        call b6_fdmg
        pop bc
        ld hl,b6_dmg
        ld a,(hl)
        ld (b6_rvp),a
        or c
        ld (hl),a
m6r_j:
        ld a,(ex_job)
        or a
        jr z,m6r6
        ld a,(b6_jrv)
        or a
        jr nz,m6r6
        ld a,(b6_jr)
        inc a
        ld b,a
        ld hl,b6_rvp
        or (hl)
        ld (hl),a
        ld a,b
        ld hl,b6_dmg
        or (hl)
        ld (hl),a
m6r6:
        ld a,(b6_rvp)
        or a
        ret z
        ld a,4
        ld (b_state),a
m6r_go:
        push ix
        push iy
        call b6_ldr
        call b6_pic
        call b6_reg
        pop iy
        pop ix
        ret

; --- (M6c2e) the loads in the job's polls, and the cage in front of the robots
b6_lpl:                         ; (x_b6_feed's poll, the VDP busy) a line of the load under way, the next load taken
        ld hl,(b6_np)           ; at its end (b6l_line's k6l0). None under way: on the R800, once a feed call, a new
        inc hl                  ; one if a home wants it (b6_want's three tries; turbo R: $2C 29 poses drawn, 28
        ld (b6_np),hl           ; superseded, against 19 and 38 without); on the Z80 it waits for the tick's loader
        ld a,(b6_lk)            ; (HB-F1XDJ: the pace and the lateness the same either way). Every register but BC
        inc a                   ; may change
        jr nz,k6lp1
        ld hl,b6_lt
        ld a,(cpu_r8)
        and (hl)
        ret z
        ld (hl),0
k6lp1:
        ld hl,(b6_nl)
        inc hl
        ld (b6_nl),hl
        ld hl,(b6_bud)          ; (one line: the budget 1; the tick's budget kept)
        push hl
        ld hl,1
        ld (b6_bud),hl
        call k6l0
        pop hl
        ld (b6_bud),hl
        ret

; The arcade draws the lifts' cage in front of both robots (REA, V): sprites_build ($1816) copies its lists into the
; sprite RAM back to front from the table $187A (the solids, list 1, 2, 3, 5, the lifts' $FFB61E, RoboCop's, ...; the
; last entry on top); boss6_spawn ($C1E8) gives $2A and $2C +$28 1, list 1 ($FF9D0C); lift_draw ($1955A) puts the cage's
; pieces into $FFB61E. So step 2 ends, for each cage block (LVD, then CG2) whose box drawn meets the union, with:
; - the union's part under the box (the tiles and the robot) into the block's cache (its ring of CG_RN lines from the
;   box's origin +11: one HMMM, two across the ring's end), so the cage's job puts back what lies under it when it moves
;   (msx/cagevdp.asm 73);
; - the cage's picture over it (LMMM TIMP from page 2's x 0-31, lines CG_PY on: its column 0 at the lift's x - 15, its
;   row r at the page line +10 + r), as the cage's job draws it (75).
b6_cage:                        ; NC: a command issued (b6_cs its next part); C: done
        ld a,(b6_cs)
        cp 8
        ccf
        ret c
        push iy
        call k6q_go
        pop iy
        ret
k6q_go:                         ; A = b6_cs (below 8)
        ld iy,LVD
        bit 2,a
        jr z,k6q1
        ld iy,CG2
k6q1:
        call k6q_box
        jr nc,k6q_nb
        ld a,(b6_cs)
        and 3
        jr z,k6q_c0
        dec a
        jr z,k6q_c1
        dec a
        jp z,k6q_p
k6q_nb:
        ld a,(b6_cs)            ; (the next block)
        and 4
        add a,4
        ld (b6_cs),a
        cp 8
        ccf
        ret c
        jr k6q_go
k6q_c0:                         ; the cache: the overlap's rows from its ring line (one copy, or to the ring's end)
        call k6q_line
        ld e,a
        ld a,(b6_gn)
        ld d,a
        add a,e
        cp CG_RN+1
        ld c,0
        ld b,2
        jr c,k6q_cc             ; (within the ring: one copy, the picture next)
        ld a,CG_RN
        sub e
        ld d,a
        ld b,1                  ; (to the ring's end, the rest next)
        jr k6q_cc
k6q_c1:                         ; the rest from the ring's line 0
        call k6q_line
        ld e,a
        ld a,CG_RN
        sub e
        ld c,a
        ld a,(b6_gn)
        sub c
        ld d,a
        ld e,0
        ld b,2
k6q_cc:                         ; E = the cache's ring line, D = the rows, C = the overlap's rows before them, B = the next part
        ld a,(b6_cs)
        and 4
        or b
        ld (b6_cs),a
        ld a,d
        ld (B6M+10),a           ; NY
        ld l,e
        ld h,0
        ld de,CG_CY
        add hl,de
        ld (B6M+6),hl           ; DY
        ld a,(b6_gu0)
        add a,c
        ld l,a
        ld h,0
        ld de,B6S_Y
        add hl,de
        ld (B6M+2),hl           ; SY
        call k6q_sx
        ld (B6M),a              ; SX
        ld hl,(b6_gx0)          ; DX: the block's cache x + the overlap's column in the box drawn
        ld e,(iy+0)
        ld d,(iy+1)
        or a
        sbc hl,de               ; (world x less map x: 256 + that column)
        ld c,l
        ld a,(iy+12)
        rlca
        ld a,CG_CX0
        jr nc,k6q_cx
        ld a,CG_CX1
k6q_cx:
        add a,c
        ld (B6M+4),a
        ld a,(b6_gw)
        ld (B6M+8),a            ; NX
        ld a,0D0h               ; HMMM
        call b6_go
        or a
        ret
k6q_p:                          ; the picture over the overlap (LMMM TIMP), its columns cut to the picture's 32
        ld a,(b6_cs)
        and 4
        add a,4
        ld (b6_cs),a            ; (the next block after it)
        ld a,(iy+12)            ; its column 0: the lift's x - 15 (lift slot k's x at LF_RAM + 14 k + 2)
        and 15
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        add hl,hl
        add hl,de
        add hl,hl
        ld de,LF_RAM+2
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        ld hl,-15
        add hl,de
        ld (b6_t0),hl
        ld de,(b6_gx0)
        call b6_umax
        ld (b6_t1),hl           ; its first world x
        ld hl,(b6_t0)
        ld de,32
        add hl,de
        push hl
        ld hl,(b6_gx0)
        ld a,(b6_gw)
        call k6_add
        pop de
        call b6_umin            ; its past last
        ld de,(b6_t1)
        or a
        sbc hl,de
        jr c,k6q_no
        jr z,k6q_no
        ld a,l
        ld (B6M+8),a            ; NX
        ld hl,(b6_t1)
        ld de,(b6_t0)
        or a
        sbc hl,de
        ld a,l
        ld (B6M),a              ; SX: the picture's column
        ld hl,(b6_t1)
        ld de,(b6_ux)
        or a
        sbc hl,de
        ld a,l
        add a,B6S_X
        ld (B6M+4),a            ; DX
        ld a,(b6_gu0)
        ld c,a
        ld l,a
        ld h,0
        ld de,B6S_Y
        add hl,de
        ld (B6M+6),hl           ; DY
        ld a,(b6_gn)
        ld (B6M+10),a           ; NY
        ld a,(b6_uy)            ; SY: CG_PY + its row: the union's page line + its first row less the row 0's line
        add a,c
        sub (iy+10)
        ld l,a
        ld h,0
        ld de,CG_PY
        add hl,de
        ld (B6M+2),hl
        ld a,098h               ; LMMM, TIMP
        call b6_go
        or a
        ret
k6q_no:
        ld a,(b6_cs)
        cp 8
        ccf
        ret c
        jp k6q_go
k6q_line:                       ; A = the cache's ring line of the overlap's first row: (+11 + b6_gk) mod CG_RN
        ld a,(iy+11)
        ld hl,b6_gk
        add a,(hl)
k6ql1:
        cp CG_RN
        ret c
        sub CG_RN
        jr k6ql1
k6q_sx:                         ; A = the overlap's first x in the scratch
        ld hl,(b6_gx0)
        ld de,(b6_ux)
        or a
        sbc hl,de
        ld a,l
        add a,B6S_X
        ret
k6q_box:                        ; IY -> a cage block: C when its box drawn meets the union (the overlap set), else NC
        ld a,(iy+3)
        or a
        ret z
        ld l,(iy+0)             ; its world x (map x + 256)
        ld h,(iy+1)
        inc h
        ld (b6_t0),hl
        ld de,(b6_ux)
        call b6_umax
        ld (b6_gx0),hl
        ld hl,(b6_t0)
        ld a,(iy+3)
        call k6_add
        push hl
        ld hl,(b6_ux)
        ld a,(b6_uw)
        call k6_add
        pop de
        call b6_umin
        ld de,(b6_gx0)
        or a
        sbc hl,de
        jr c,k6q_nn
        jr z,k6q_nn
        ld a,l
        ld (b6_gw),a
        ld a,(dr0)              ; its first line, world: the one in the rows held with its page line
        call k6_x16
        ld a,(iy+2)
        sub l
        ld e,a
        ld d,0
        add hl,de
        ld de,(b6_uy)
        or a
        sbc hl,de               ; (its first line less the union's, signed)
        ld c,(iy+4)
        bit 7,h
        jr z,k6q_dp
        ld a,l                  ; (above: from the union's row 0, the box's row -d)
        neg
        cp c
        jr nc,k6q_nn
        ld (b6_gk),a
        ld b,a
        ld a,c
        sub b
        ld hl,b6_uh
        cp (hl)
        jr c,k6q_d1
        ld a,(hl)
k6q_d1:
        ld (b6_gn),a
        xor a
        ld (b6_gu0),a
        scf
        ret
k6q_dp:
        ld a,h
        or a
        jr nz,k6q_nn
        ld a,l
        ld hl,b6_uh
        cp (hl)
        jr nc,k6q_nn
        ld (b6_gu0),a
        ld b,a
        ld a,(hl)
        sub b
        cp c
        jr c,k6q_d2
        ld a,c
k6q_d2:
        ld (b6_gn),a
        xor a
        ld (b6_gk),a
        scf
        ret
k6q_nn:
        or a
        ret
