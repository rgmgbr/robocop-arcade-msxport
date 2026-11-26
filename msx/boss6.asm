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
; then on (state 4) the locks 0 every tick, both robots' logic and boss_pair_bar's choice. The V9938 keeps the robots
; dormant until M6c3: the point, the fade, the tune and the locks only.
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
B6_CHUNK:  equ 1024             ; the bytes loaded a tick, whole lines (msx/ed209.asm ED_CHUNK)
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
        ld a,(is9958)
        or a
        ret z                   ; (the V9938: the robots dormant until M6c3)
        call b6_hold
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
        ld a,(is9958)
        or a
        ret z
        call x_b6_tick
        call x_b6_bar
        ld (b_hp),a
        call b6_away
        jp b6_ldr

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
b6_dome:                        ; NZ when a dome robot is drawn (SB_D: an x not FFFFh)
        ld hl,B6_SBD
        ld b,B6_SBN
k6w1:
        ld a,(hl)
        inc hl
        and (hl)
        inc a
        ret nz
        inc hl
        inc hl
        inc hl
        inc hl
        djnz k6w1
        ret

; the loader: B6_CHUNK bytes a tick, whole lines; each home loaded with what its robot shows now ($2C's body first,
; then $2A's, then $2C's gun), the left facing a line read backwards with its nibbles swapped (msx/boss5.asm b5_ldr)
b6_ldr:
        ld hl,B6_CHUNK
        ld (b6_bud),hl
k6l0:
        ld a,(b6_lk)
        inc a
        jr nz,b6l_line
        ld c,1
        call b6_want
        jr c,b6l_new
        ld c,0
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
        ld a,(b6_aw)            ; (page 3's homes: not while away)
        or a
        ret nz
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
