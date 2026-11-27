; msx/ed25.asm (included by msx/far22.asm, run from FAR22_BANK at A000h; F12b0): map 7's ED-209 with a missile pod
; ($25, obj_25 $BA9C) and its homing missile ($26, obj_26 $C24C): their logic, a tick at a time, on ED-209's engine's
; object (msx/ed209.asm EDO, the tile cache's RAM: free while the camera stays at 515) and the enemies' bullets
; (msx/bullets.asm eb_fire: the shells, type 5, and the lob, type 7). tools/ed25sim.py is the same logic in Python,
; exact tick for tick against MAME's run4 and run6 (docs/dossiers/F12_map7.md 6); its docstring names the routines.
;
; Not here yet (F12b1 put the boss point and the spawn in, x_e25_vt): its picture (ED-209's cells from the blob ED7, tools/msxed25.py,
; the left facing mirrored while loading), his shots' hits and its touch (ED-209's ed_hits, at 80 %), the ENEMY bar
; (hud_enemy_init) and its voices, the missiles' sprites (tools/msxmiss26.py) and their touch and hits on him, the
; lob's speed 24 (eb_fire's speed is the shells' 22) and the crouch's aim (y - 48 while $FFB249 = 4).
;
; ED-209's object: the same places as msx/ed209.asm's ex_* (keep them in step: ED's code draws, loads and hits it)
E5O:       equ tc_slot
e5_x:      equ E5O             ; word: world x (its feet)
e5_y:      equ E5O+2           ; word: world y
e5_f:      equ E5O+4           ; its body's frame 1-8 (+$12)
e5_face:   equ E5O+5           ; 1: it faces left (+$14)
e5_act:    equ E5O+6           ; its action 0-2 (+$18)
e5_tk:     equ E5O+7           ; word: +$1A
e5_str:    equ E5O+9           ; the ticks to its next stride (+$1C)
e5_x0:     equ E5O+10          ; word: where its walk began (+$3A)
e5_gc:     equ E5O+12          ; its gun's counter (+$46)
e5_gf:     equ E5O+13          ; its gun's frame 1-3 (+$38)
e5_dir:    equ E5O+14          ; its shells' direction (+$45)
e5_hp:     equ E5O+15          ; its energy (+$17; 0: its death script)
e5_vx:     equ E5O+18          ; this tick's stride (-16, 0, +16; +$A's whole pixels)
; its own (past ED's EDO_LEN, 58)
e5_stop:   equ E5O+58          ; the stomp's stop (+$41: 24 ticks)
e5_tube:   equ E5O+59          ; the last tube (+$40, 1-3)
e5_lob:    equ E5O+60          ; the lob's pose (+$44: 24 ticks; its picture, F12b)
e5_var:    equ E5O+61          ; its variant (+$01; 2: missiles near too, aimed at the launch's spot)
e5_die:    equ E5O+62          ; 0 alive; else its death script's next pair + 1 (FFh: gone)
e5_dw:     equ E5O+63          ; the pair's ticks left
M26:       equ E5O+64          ; the missiles: M26_N slots of M26_LEN
M26_N:     equ 3               ; (MAME: 2 at most at once in run4 and run6)
M26_LEN:   equ 20
                               ; +0: 0 free, 1 its first tick to come, 2 flying
M26_XF:    equ 1               ; x: fraction, then the word (16.8: proj_dirs' units x 24 have no low byte)
M26_X:     equ 2
M26_YF:    equ 4
M26_Y:     equ 5
M26_VX:    equ 7               ; word: 8.8
M26_VY:    equ 9
M26_DIR:   equ 11              ; 0-15 (+$3E)
M26_CNT:   equ 12              ; ticks to its next turn (+$1A)
M26_AGE:   equ 13              ; word: its ticks (+$24; 256: gone)
M26_FL:    equ 15              ; the launch flash's ticks (0-8: a frame every 2)
M26_LX:    equ 16              ; word: the launch spot (+$3A, +$3C)
M26_LY:    equ 18
M26_FLOOR: equ 480             ; (I) the fight's floor: below it the ground (ground_probe)
E5_END:    equ M26+M26_N*M26_LEN
        if E5_END > tc_slot+256
        error "msx/ed25.asm: its state past the tile cache's first 256 bytes"
        endif

; --- (F12b1) the boss point (t02_map7 $98B8; docs/dossiers/F12_map7.md 2, 5), map 7's boss bank's tick (st_bbank FAR22):
; the camera at y 256 and x >= 256 (the arcade's $100 and $200) is T, once no crates' explosion is under way (msx/boss6.asm
; x_b6_vt's rule): every lock (cam_blk |= 0Fh, the arcade's $FFB540 |= $0F, kept every tick: the camera stays still in
; the fight, MAME's at 515) and the tune's fade (task_01, $FFB3D1); T + 63 the boss tune ($38: the MSX's 2). MAME run4:
; camera 511 at frame 1472, 513 and the locks at 1474, 515 and $25's first tick at 1476, then 515 held.
; $25 comes from the kidnapper $27's action 2 ($C514, its first tick), $27's action 1 ($C4F8) having waited for
; |camera x - 736| < 224 (the arcade's camera past 512: the port's cam_x past 256). $27 and $28 are F12c's: until then
; the same two ticks are kept here (e5_on 1 armed, 2 spawned): spawn_25 at the tick after the camera passed 256, its
; first tick at once (MAME 1476: frame 1, action 0, energy 60).
        if M7_ON                ; (the product, M7_ON 0, keeps F12b0's bytes)
E5Q_T:     equ ED_PH+3         ; word: the ticks since T (as msx/boss5.asm B5Q_T, msx/boss6_eq.inc B6Q_T)
e5_on:     equ ED_PH+5         ; 1 byte: 0 none, 1 $27's action 2 due (armed), 2 $25 spawned
x_e25_vt:
        ld a,(ED_PH)
        or a
        jr nz,e5v_on
        ld hl,(cam_y)           ; (phase 0) the boss point
        ld de,256
        or a
        sbc hl,de
        ret nz
        ld hl,(cam_x)
        ld de,256
        or a
        sbc hl,de
        ret c
        ld a,(ED_PH+2)          ; (bm_on: a crates' explosion under way keeps its bytes)
        or a
        ret nz
        inc a
        ld (ED_PH),a
        ld a,MQ_FADE
        ld (mus_q),a
        ld hl,0
        ld (E5Q_T),hl
        xor a
        ld (e5_on),a
        jr e5v_27               ; ($27's wait is tested in T's tick too: MAME 1474, the locks and its action 2 at once)
e5v_on:                         ; (the locks from T + 1: MAME's camera made one more move after T's, 513 to 515; the port's
        call e5v_lk             ; camera moves before this tick's lock, so T + 1's move is the arcade's last: cam_x 259)
        ld a,(ED_PH)
        cp 2
        jr nc,e5v_27
        ld hl,(E5Q_T)
        inc hl
        ld (E5Q_T),hl
        ld de,63
        or a
        sbc hl,de
        jr c,e5v_27
        ld a,2                  ; T + 63: the boss tune
        ld (ED_PH),a
        ld (mus_q),a
e5v_27:
        ld a,(e5_on)
        cp 2
        jr nz,e5v_n2
        call x_e25_tick         ; spawned: its tick and the missiles', then its picture's (F12b2: msx/ed25pic.asm)
        jp e7_tick
e5v_n2:
        or a
        jr nz,e5v_sp
        ld hl,(cam_x)           ; $27's action 1: the camera past 256 (the arcade's 512)
        ld de,257
        or a
        sbc hl,de
        ret c
        ld a,1
        ld (e5_on),a
        ret
e5v_sp:                         ; $27's action 2's first tick: spawn_25, energy 60 (class 2, Normal), its first tick
        ld a,2
        ld (e5_on),a
        call e7_hold            ; (F12b2) its homes in page 2 held before its bytes are set (tc_slot's entries)
        ld a,60
        call x_e25_init
        call x_e25_tick
        jp e7_tick
e5v_lk:
        ld a,0Fh                ; every lock
        ld hl,cam_blk
        or (hl)
        ld (hl),a
        ret
        endif

; --- its spawn (spawn_25 $C75E, from $27's action 2): v1 at (832, 479), energy A (60; 30 on Easy), facing left
x_e25_init:
        ld (e5_hp),a
        ld hl,832
        ld (e5_x),hl
        ld hl,479
        ld (e5_y),hl
        ld hl,E5O+4             ; frame .. its own bytes: 0 (the action 0's first tick sets them)
        ld b,15-4
        xor a
e5i1:
        ld (hl),a
        inc hl
        djnz e5i1
        ld hl,e5_stop
        ld b,E5_END-e5_stop
e5i2:
        ld (hl),a
        inc hl
        djnz e5i2
        ld (e5_vx),a
        inc a
        ld (e5_var),a
        ret

; --- the tick (bb_call: msx/far22.asm j_vb_tick)
x_e25_tick:
        ld a,(e5_die)
        or a
        jr nz,e5_death
        ld a,(e5_hp)            ; (ED's ed_hits: at 0 the kill; obj_damage_d7 clears the action: the script from
        or a                    ; its first pair)
        jr nz,e5_alive
        ld a,1
        ld (e5_die),a
        xor a
        ld (e5_dw),a
        jr e5_death
e5_alive:
        call e5_logic
        jp m26_tick

; --- its death (obj_step6 $4DAA, $50BC): a pair a step, an explosion (kind 2, sound $25) at death_boom_offsets
; ($5206, at 80 %) from its feet, then t + 1 ticks; after the 32nd it is gone
e5_death:
        call m26_tick
        ld a,(e5_die)
        inc a
        ret z                   ; (gone)
        ld hl,e5_dw
        ld a,(hl)
        or a
        jr z,e5d1
        dec (hl)
        ret
e5d1:
        ld a,(e5_die)
        cp 33
        jr c,e5d2
        ld a,0FFh
        ld (e5_die),a
        ret
e5d2:
        ld c,a                  ; C = the pair + 1
        inc a
        ld (e5_die),a
        ld b,0
        ld hl,e5_dtab-1
        add hl,bc
        ld a,(hl)
        ld (e5_dw),a
        ld hl,e5_boom-2         ; its place
        add hl,bc
        add hl,bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        call e5_place0
        jp ex_spawn             ; (msx/weapons.asm x_ex_spawn: a sprite explosion; sound $25 there)

e5_dtab:                        ; $50BC's t by pair (F2, t; the explosion kind 2 each), t + 1 ticks
        db 2,2,2,2,4,2,4,2,4,2,2,2,2,4,2,2,4,2,4,2,2,4,2,4,2,2,2,2,6,2,2,4
e5_boom:                        ; $5206 by pair at 80 %: dx (facing right), dy
        db 0,13, 19,6, -19,6, 35,10, -35,10, 6,-3, -6,-3, 13,-19, -13,-19, 0,13, 19,6, -19,6, 35,10, -35,10
        db 0,-26, 13,-32, -13,-32, 6,-3, -6,-3, 0,-38, 16,-45, -16,-45, 13,-19, -13,-19, 0,-51, 10,-54
        db -10,-54, 22,-58, -22,-58, 0,-26, 13,-32, -13,-32

; --- alive: its actions ($BE94: $BABA, $BB22, $BE32)
e5_logic:
        xor a                   ; (+$A 0 each tick)
        ld (e5_vx),a
        ld a,(e5_act)
        or a
        jr nz,e5_walk
        ld hl,(e5_tk)           ; 0 ($BABA): 48 ticks, facing left, gun frame 1
        ld a,h
        or l
        jr nz,e5a1
        inc a
        ld (e5_f),a
        ld (e5_face),a
        ld (e5_gf),a
        ld hl,48
e5a1:
        dec hl
        ld (e5_tk),hl
        ld a,h
        or l
        ret nz
        inc a
        ld (e5_act),a
        ret
e5_walk:                        ; 1 ($BB22) left, 2 ($BE32) right: 208 px from where it began, a stride every 5 ticks
        ld hl,(e5_tk)
        ld a,h
        or l
        jr nz,e5w1
        inc hl
        ld (e5_tk),hl
        ld hl,(e5_x)
        ld (e5_x0),hl
e5w1:
        ld a,(e5_stop)
        or a
        jr nz,e5_attack
        ld hl,(e5_x)
        ld de,(e5_x0)
        or a
        sbc hl,de
        call c,neg_hl
        ld de,208
        or a
        sbc hl,de
        jr c,e5w2
        ld a,(e5_act)           ; past 207: the other action, nothing else this tick
        xor 3
        ld (e5_act),a
        ld hl,0
        ld (e5_tk),hl
        ret
e5w2:
        ld hl,e5_str
        ld a,(hl)
        or a
        jr z,e5w3
        dec (hl)
        jr e5_attack
e5w3:
        ld a,(e5_act)
        dec a
        ld a,-16
        jr z,e5w4
        ld a,16
e5w4:
        ld (e5_vx),a
        call e5_stride
e5_attack:                      ; v25_attack ($BB84), then the mover's stride
        call e5_gun
        call e5_stomp
        ld a,(e5_vx)
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(e5_x)
        add hl,de
        ld (e5_x),hl
        ret

e5_stride:                      ; robot_stride5 ($BF90): +$1C 4, its frame + 1 walking its facing's way, else - 1
        ld a,4
        ld (e5_str),a
        ld a,(e5_vx)
        rlca
        and 1                   ; (1: to the left)
        ld hl,e5_face
        cp (hl)
        ld hl,e5_f
        jr nz,e5s1
        inc (hl)
        ld a,(hl)
        cp 9
        jr c,e5s2
        ld (hl),1
        jr e5s2
e5s1:
        dec (hl)
        jr nz,e5s2
        ld (hl),8
e5s2:                           ; its stomp ($B9BC: $BDBC[frame] 0, frames 1 and 5): sound $20
        ld a,(hl)
        cp 1
        jr z,e5s3
        cp 5
        ret nz
e5s3:
        ld a,020h
        jp sfx

e5_gun:                         ; every 48 ticks: at 32 the aim, at 32, 28 and 24 a shell (type 5)
        ld hl,e5_gc
        ld a,(hl)
        or a
        jr nz,e5g1
        ld a,48
e5g1:
        dec a
        ld (hl),a
        cp 32
        jr z,e5_aim
        cp 28
        jr z,e5_fire
        cp 24
        ret nz
        jr e5_fire
e5_aim:                         ; obj_dir16 from (x, y - 80): $BDC6's facing, direction and gun frame
        ld hl,(e5_x)
        ld (en_x),hl
        ld hl,(e5_y)
        ld de,-80
        add hl,de
        ld (en_y),hl
        call en_dir16
        and 15
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,e5_aims
        add hl,de
        ld a,(hl)
        ld (e5_face),a
        inc hl
        ld a,(hl)
        ld (e5_dir),a
        inc hl
        ld a,(hl)
        ld (e5_gf),a
e5_fire:                        ; at the gun's place + its frame's muzzle (dx mirrored), + this tick's stride
        call e5_gunxy
        ld a,(e5_gf)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,e5_muzzle
        add hl,de
        ld a,(hl)
        add a,c
        ld c,a
        inc hl
        ld a,(hl)
        add a,b
        ld b,a
        call e5_place
        ld a,(e5_dir)
        ld c,5
        jp eb_fire              ; (its view gate, as proj_spawn's: no shell, no sound past the view's edge)

e5_stomp:                       ; ($BC80) a stride onto frame 1 or 5: 24 ticks' stop; at 3 left, a missile or a lob
        ld hl,e5_stop
        ld a,(hl)
        or a
        jr nz,e5t1
        ld a,(e5_str)
        cp 4
        ret nz
        ld a,(e5_f)
        cp 1
        jr z,e5t0
        cp 5
        ret nz
e5t0:
        ld (hl),24
        ret
e5t1:
        dec (hl)
        ld a,(hl)
        cp 3
        ret nz
        ld a,(e5_var)
        cp 2
        jr z,e5_missile
        ld hl,(rx)              ; him 144 px or more away: a missile; nearer, the lob
        ld de,(e5_x)
        or a
        sbc hl,de
        call c,neg_hl
        ld de,144
        or a
        sbc hl,de
        jr nc,e5_missile
        ld a,24
        ld (e5_lob),a
        call e5_gunxy
        ld a,c
        add a,E25_LOB_DX
        ld c,a
        ld a,b
        add a,E25_LOB_DY
        ld b,a
        call e5_place
        push hl
        push de
        ld hl,(rx)              ; $B when he is left of it, else $D
        ld de,(e5_x)
        or a
        sbc hl,de
        ld a,0Bh
        jr c,e5t2
        ld a,0Dh
e5t2:
        pop de
        pop hl
        ld c,7
        jp eb_fire
e5_missile:                     ; the next tube (1-3) of the pod: a $26 at the gun's place + the tube's
        ld a,(e5_tube)
        inc a
        cp 4
        jr c,e5m1
        ld a,1
e5m1:
        ld (e5_tube),a
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,e5_tubes
        add hl,de
        push hl
        call e5_gunxy
        pop hl
        ld a,(hl)
        add a,c
        ld c,a
        inc hl
        ld a,(hl)
        add a,b
        ld b,a
        call e5_place
        jp m26_new

e5_gunxy:                       ; BC = the gun's place by body frame (C dx facing right, B dy)
        ld a,(e5_f)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld hl,e5_gun_at
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        ret

e5_place:                       ; C = dx (facing right), B = dy: HL = x +- dx + this tick's stride, DE = y + dy
        call e5_place0
        push de
        ld a,(e5_vx)
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        pop de
        ret
e5_place0:                      ; (the same without the stride)
        ld a,(e5_face)
        or a
        ld a,c
        jr z,e5p1
        neg
e5p1:
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(e5_x)
        add hl,de
        push hl
        ld a,b
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(e5_y)
        add hl,de
        ex de,hl
        pop hl
        ret

e5_aims:                        ; $BDC6 by direction 0-15: its facing, the shells' direction, the gun frame
        db 0,1,1,0, 0,1,1,0, 0,2,2,0, 0,3,3,0, 0,3,3,0, 1,5,3,0, 1,6,2,0, 1,7,1,0
        db 1,7,1,0, 1,7,1,0, 1,7,1,0, 1,7,1,0, 1,7,1,0, 0,1,1,0, 0,1,1,0, 0,1,1,0
e5_gun_at:                      ; $BE06 at 80 % by body frame 1-8 (tools/msxed25.py e25_gun_at)
        db 28,-59, 28,-62, 28,-64, 28,-64, 28,-59, 28,-62, 28,-64, 28,-64
e5_muzzle:                      ; $BE26 at 80 % by gun frame 1-3
        db 14,4, 7,18, -5,30
e5_tubes:                       ; $BDB0 at 80 % by tube 1-3
        db -29,-11, -37,-11, -45,-11
E25_LOB_DX: equ -32             ; $BD74 at 80 %
E25_LOB_DY: equ -27

; --- the missiles ($26)
m26_new:                        ; HL = x, DE = y: a missile in a free slot (none free: none, as obj_new's full table)
        push hl
        ld ix,M26
        ld b,M26_N
        ld hl,M26_LEN
m26n1:
        ld a,(ix+0)
        or a
        jr z,m26n2
        ex de,hl
        add ix,de
        ex de,hl
        djnz m26n1
        pop hl
        ret
m26n2:
        pop hl
        ld (ix+0),1
        ld (ix+M26_XF),0
        ld (ix+M26_X),l
        ld (ix+M26_X+1),h
        ld (ix+M26_LX),l
        ld (ix+M26_LX+1),h
        ld (ix+M26_YF),0
        ld (ix+M26_Y),e
        ld (ix+M26_Y+1),d
        ld (ix+M26_LY),e
        ld (ix+M26_LY+1),d
        xor a
        ld (ix+M26_AGE),a
        ld (ix+M26_AGE+1),a
        ld (ix+M26_FL),a
        ret

m26_tick:                       ; each missile's run (obj_26 $C24C), then the mover
        ld ix,M26
        ld b,M26_N
m26t1:
        push bc
        ld a,(ix+0)
        or a
        call nz,m26_one
        ld de,M26_LEN
        add ix,de
        pop bc
        djnz m26t1
        ret
m26_one:
        dec a
        jr nz,m26o1
        ld (ix+0),2        ; its first tick: up, the next turn 2 ticks on, sound $21
        ld (ix+M26_CNT),1
        ld (ix+M26_DIR),12
        ld a,021h
        call sfx
        jr m26_vel
m26o1:
        ld a,(ix+M26_CNT)
        or a
        jr z,m26_turn
        dec (ix+M26_CNT)
        jr m26_move
m26_turn:                       ; every 5 ticks one sixteenth towards (his x, his y - 32)
        ld (ix+M26_CNT),4
        ld l,(ix+M26_X)
        ld h,(ix+M26_X+1)
        ld (en_x),hl            ; (variant 2's aim at his place at the launch is left out: map 7's $25 is v1)
        ld l,(ix+M26_Y)         ; (en_dir16 aims at his feet: its y + 32 is the same as his y - 32)
        ld h,(ix+M26_Y+1)
        ld de,32
        add hl,de
        ld (en_y),hl
        call en_dir16
        ld c,a
        ld a,(ix+M26_DIR)
        cp c
        jr z,m26_vel
        neg                     ; (16 - its direction) & 15, + the new one: bit 3 clear, + 1; else - 1
        and 15
        add a,c
        bit 3,a
        ld a,(ix+M26_DIR)
        jr nz,m26u2
        inc a
        jr m26u3
m26u2:
        dec a
m26u3:
        and 15
        ld (ix+M26_DIR),a
m26_vel:                        ; its speed: 24 x proj_dirs' unit ($70D2), 8.8 a tick
        ld a,(ix+M26_DIR)
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,m26_vtab
        add hl,de
        ld a,(hl)
        ld (ix+M26_VX),a
        inc hl
        ld a,(hl)
        ld (ix+M26_VX+1),a
        inc hl
        ld a,(hl)
        ld (ix+M26_VY),a
        inc hl
        ld a,(hl)
        ld (ix+M26_VY+1),a
m26_move:
        ld a,(ix+M26_VX+1)      ; x += vx (16.8)
        rla
        sbc a,a
        ld d,a
        ld a,(ix+M26_XF)
        add a,(ix+M26_VX)
        ld (ix+M26_XF),a
        ld a,(ix+M26_X)
        adc a,(ix+M26_VX+1)
        ld (ix+M26_X),a
        ld a,(ix+M26_X+1)
        adc a,d
        ld (ix+M26_X+1),a
        ld a,(ix+M26_VY+1)      ; y += vy
        rla
        sbc a,a
        ld d,a
        ld a,(ix+M26_YF)
        add a,(ix+M26_VY)
        ld (ix+M26_YF),a
        ld a,(ix+M26_Y)
        adc a,(ix+M26_VY+1)
        ld (ix+M26_Y),a
        ld a,(ix+M26_Y+1)
        adc a,d
        ld (ix+M26_Y+1),a
        ld a,(ix+M26_FL)        ; the launch flash: 8 ticks
        cp 8
        jr nc,m26m1
        inc (ix+M26_FL)
m26m1:
        inc (ix+M26_AGE)        ; 256 ticks: its end
        jr nz,m26m2
        inc (ix+M26_AGE+1)
        jr m26_end
m26m2:
        ld l,(ix+M26_Y)         ; (I) the ground: the fight's floor
        ld h,(ix+M26_Y+1)
        ld de,M26_FLOOR
        or a
        sbc hl,de
        ret c
m26_end:                        ; (F12b: its explosion, sound $25, as obj_damage_d7 with 240)
        ld (ix+0),0
        ret

m26_vtab:                       ; by direction 0-15: vx, vy (8.8) = $70D2's units x 24 / 65536 x 256
        dw 1152,0, 1080,576, 816,1080, 576,1416, 0,1536, -456,1416, -816,1080, -1080,576
        dw -1152,0, -1080,-576, -816,-1080, -456,-1416, 0,-1536, 456,-1416, 816,-1080, 1080,-576
