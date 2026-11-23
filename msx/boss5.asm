; msx/boss5.asm (included by msx/far26.asm, run from FAR26_BANK at A000h; F10d): map 5's boss $2D (obj_2a $BFD2,
; boss5_spawn $C22A; docs/dossiers/F10_map5.md 5): its logic, a tick at a time, on ED-209's engine's object (msx/ed209.asm
; EDO, the tile cache's RAM: free while the camera stays at the boss point) and the enemies' bullets (msx/bullets.asm
; eb_fire, rescaled to the type's speed as msx/far23.asm x_pj_fire does). tools/boss5sim.py is the same logic in
; Python, exact tick for tick against MAME's walk1 (786 of 786 ticks, 24 of 24 shots and lobs); its docstring names
; the routines.
;
; F10d2: the boss point, the locks, the fade, the tune and the spawn at T + 63, its hits, its touch, the ENEMY bar,
; entry 10's dark green, the kill (the clock, the points), the death script and the clear (x_b5_vt, at the end). Not
; here yet (F10d3): its picture on boss4's page-flip job (msx/boss4.asm; the blob BS5, tools/msxboss5.py: the left
; facing mirrored while loading). Map 5's st_bbank is FAR26 in lab 83's builds only (tools/mkrom.py), 0 in the
; product until the picture is in.
;
; ED-209's object's layout (msx/ed209.asm ex_*), at tc_slot + 448 (F10d2): tile numbers 448-511 are none of map 5's
; (331 tiles), so a tile drawn in the fight (a crate broken, msx/solids.asm through tc_get) never writes over it, nor
; it over the tile cache's table (ED's EDO, tc_slot + 0-62, holds tiles 0-62's slots)
B5O:       equ tc_slot+448
b5_x:      equ B5O             ; word: world x (its feet)
b5_y:      equ B5O+2           ; word: world y
b5_f:      equ B5O+4           ; its body's frame 1-8 (+$12)
b5_face:   equ B5O+5           ; 1: it faces left (+$14)
b5_act:    equ B5O+6           ; its action 0-2 (+$18)
b5_tk:     equ B5O+7           ; word: +$1A
b5_str:    equ B5O+9           ; the ticks to its next stride (+$1C)
b5_x0:     equ B5O+10          ; word: where its walk began (+$3A)
b5_hp:     equ B5O+15          ; its energy (+$17; 0: its death script)
b5_vx:     equ B5O+18          ; this tick's stride (-16, 0, +16; +$A's whole pixels)
b5_ph:     equ B5O+16          ; (F10d2) 1: this punch of his has hit it
b5_cool:   equ B5O+17          ; ticks before its touch costs him again
b5_fl:     equ B5O+19          ; its hit's flash: ticks left (FUN_4BA2's +$2B)
b5_gt:     equ B5O+20          ; the ticks since it went (b5_die FFh): the clear 5 ticks after (walk1 1597, 1602)
; its own (past ED's EDO_LEN, 58)
b5_var:    equ B5O+58          ; its variant (+$01: 1 map 5's, 2 map 6's $2A v2)
b5_die:    equ B5O+59          ; 0 alive; else its death script's next pair + 1 (FFh: gone)
b5_dw:     equ B5O+60          ; the pair's ticks left
b5_vc:     equ B5O+61          ; its voice's count ($FFB554, from its first tick)
b5_bst:    equ B5O+62          ; the ENEMY bar's cell (hud_enemy_init's $FFB578: the energy >> 3, 1 at least)
B5_END:    equ B5O+63
        if B5_END > tc_slot+TC_TILES
        error "msx/boss5.asm: B5O past the tile cache's tc_slot"
        endif
B5Q_T:     equ ED_PH+3          ; word: the ticks since T (the boss point)
B5_X0:     equ 1856            ; boss5_spawn: v1 at (1856, 479)
B5_Y:      equ 479

; --- its spawn (boss5_spawn $C22A): A = its energy (energy_by_difficulty, class 2: Normal 40), C = its variant
x_b5_init:
        ld (b5_hp),a
        srl a
        srl a
        srl a
        jr nz,b5i0
        inc a
b5i0:
        ld (b5_bst),a
        ld a,c
        ld (b5_var),a
        ld hl,B5_X0
        ld (b5_x),hl
        ld hl,B5_Y
        ld (b5_y),hl
        xor a
        ld hl,B5O+4             ; frame .. x0: 0 (the action 0's first tick sets them)
        ld b,8
b5i1:
        ld (hl),a
        inc hl
        djnz b5i1
        ld (b5_vx),a
        ld (b5_die),a
        ld (b5_dw),a
        inc a                   ; (the spawn's tick counted: walk1's voices at 707, 755, 851 from 692's spawn)
        ld (b5_vc),a
        ret

; --- the tick (from its boss bank's tick, once spawned)
x_b5_tick:
        ld a,(b5_die)
        or a
        jr nz,b5_death
        ld a,(b5_hp)            ; (the hits: at 0 the kill; obj_damage_d7 clears the action: the script from its
        or a                    ; first pair)
        jr nz,b5_alive
        inc a
        ld (b5_die),a
        xor a
        ld (b5_dw),a
        jr b5_death
b5_alive:
        call b5_logic
        jp b5_voice

; --- its death (obj_step6 $4DAA, $4FB8 + 4 x $2D -> $50BC, ED-209's): a pair a step, an explosion (kind 2, sound $25)
; at death_boom_offsets ($5206, at 80 %) from its feet, then t + 1 ticks; after the 32nd it is gone
b5_death:
        ld a,(b5_die)
        inc a
        ret z                   ; (gone)
        ld hl,b5_dw
        ld a,(hl)
        or a
        jr z,b5d1
        dec (hl)
        ret
b5d1:
        ld a,(b5_die)
        cp 33
        jr c,b5d2
        ld a,0FFh
        ld (b5_die),a
        ret
b5d2:
        ld c,a                  ; C = the pair + 1
        inc a
        ld (b5_die),a
        ld b,0
        ld hl,b5_dtab-1
        add hl,bc
        ld a,(hl)
        ld (b5_dw),a
        ld hl,b5_boom-2         ; its place
        add hl,bc
        add hl,bc
        ld c,(hl)
        inc hl
        ld b,(hl)
        call b5_place0
        jp ex_spawn             ; (msx/weapons.asm x_ex_spawn: a sprite explosion; sound $25 there)

b5_dtab:                        ; $50BC's t by pair (F2, t; the explosion kind 2 each), t + 1 ticks
        db 2,2,2,2,4,2,4,2,4,2,2,2,2,4,2,2,4,2,4,2,2,4,2,4,2,2,2,2,6,2,2,4
b5_boom:                        ; $5206 by pair at 80 %: dx (facing right), dy (msx/ed25.asm e5_boom's)
        db 0,13, 19,6, -19,6, 35,10, -35,10, 6,-3, -6,-3, 13,-19, -13,-19, 0,13, 19,6, -19,6, 35,10, -35,10
        db 0,-26, 13,-32, -13,-32, 6,-3, -6,-3, 0,-38, 16,-45, -16,-45, 13,-19, -13,-19, 0,-51, 10,-54
        db -10,-54, 22,-58, -22,-58, 0,-26, 13,-32, -13,-32

; --- alive: its actions ($C1DC: v2a_act0 $BFF0, v2a_act1 $C048, v2a_act2 $C162)
b5_logic:
        ld a,(b5_act)
        or a
        jr nz,b5_walk
        ld hl,(b5_tk)           ; 0: on its first tick frame 1, facing left, +$3A x, 64 ticks (v2: 120)
        ld a,h
        or l
        jr nz,b5a1
        inc a
        ld (b5_f),a
        ld (b5_face),a
        ld hl,(b5_x)
        ld (b5_x0),hl
        ld hl,64
        ld a,(b5_var)
        cp 2
        jr nz,b5a1
        ld hl,120
b5a1:
        dec hl
        ld (b5_tk),hl
        ld a,h
        or l
        ret nz
        inc a
        ld (b5_act),a
        ret
b5_walk:                        ; 1 left, 2 right: 224 px from where it began (v2: 144), a stride every 5 ticks
        ld hl,(b5_tk)
        ld a,h
        or l
        jr nz,b5w1
        inc hl
        ld (b5_tk),hl
        ld hl,(b5_x)
        ld (b5_x0),hl
b5w1:
        xor a                   ; (+$A 0 each tick)
        ld (b5_vx),a
        ld hl,(b5_x)
        ld de,(b5_x0)
        or a
        sbc hl,de
        call c,neg_hl
        ld de,224
        ld a,(b5_var)
        cp 2
        jr nz,b5w2
        ld de,144
b5w2:
        or a
        sbc hl,de
        jr c,b5w3
        ld a,(b5_act)           ; that far: the other action, nothing else this tick
        xor 3
        ld (b5_act),a
        ld hl,0
        ld (b5_tk),hl
        ret
b5w3:
        ld hl,b5_str
        ld a,(hl)
        or a
        jr z,b5w4
        dec (hl)
        jr b5_attack
b5w4:
        ld a,(b5_act)
        dec a
        ld a,-16
        jr z,b5w5
        ld a,16
b5w5:
        ld (b5_vx),a
        call b5_stride
        ld a,(b5_var)
        cp 2
        jr nz,b5_attack
        ld a,8
        ld (b5_str),a
b5_attack:                      ; v2a_attack ($C0CA), then the mover's stride
        call b5_fire
        ld a,(b5_vx)
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(b5_x)
        add hl,de
        ld (b5_x),hl
        ret

b5_stride:                      ; robot_stride5 ($BF90): +$1C 4, its frame + 1 walking its facing's way, else - 1
        ld a,4
        ld (b5_str),a
        ld a,(b5_vx)
        rlca
        and 1                   ; (1: to the left)
        ld hl,b5_face
        cp (hl)
        ld hl,b5_f
        jr nz,b5s1
        inc (hl)
        ld a,(hl)
        cp 9
        jr c,b5s2
        ld (hl),1
        jr b5s2
b5s1:
        dec (hl)
        jr nz,b5s2
        ld (hl),8
b5s2:                           ; its stomp (FUN_B9BC: $BDBC[frame] 0, frames 1 and 5): sound $20
        ld a,(hl)
        cp 1
        jr z,b5s3
        cp 5
        ret nz
b5s3:
        ld a,020h
        jp sfx

b5_fire:                        ; on a stride onto frame 1 or 5 (+$1C 4, $BDBC 0): it faces him; walking left a type-8
        ld a,(b5_str)           ; shot (obj_muzzle's $6F92 record: speed 64, direction 0, mirrored), walking right a
        cp 4                    ; type-7 lob ($718: speed 24) from $BE06 - (40, 34), + this tick's stride
        ret nz
        ld a,(b5_f)
        cp 1
        jr z,b5f0
        cp 5
        ret nz
b5f0:
        ld hl,(rx)              ; +$14: he is left of it (rx < x)
        ld de,(b5_x)
        or a
        sbc hl,de
        ld a,0
        rla
        ld (b5_face),a
        ld a,(b5_f)
        dec a
        add a,a
        ld e,a
        ld d,0
        ld a,(b5_act)
        cp 1
        jr nz,b5_lob
        push de                 ; proj_spawn's view gate on the arcade's place (x +- 58: the 80 % muzzle may be
        ld bc,58                ; in the view where the arcade's is not, at its right edge: 5 shots more in
        call b5_place0          ; walk1's fight, the lab's first run)
        call b5_out
        pop de
        ret c
        ld hl,b5_shot
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        call b5_place0
        ld a,(b5_face)          ; direction 0, mirrored: 8
        add a,a
        add a,a
        add a,a
        ld c,8
        ld b,64
        jr b5_pj
b5_lob:
        push de                 ; (the view gate on the arcade's place: x +- ($BE06's 35 - 40) + the stride)
        ld bc,-5 & 0FFh
        call b5_place0
        ld a,(b5_vx)
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        call b5_out
        pop de
        ret c
        ld hl,b5_lobt
        add hl,de
        ld c,(hl)
        inc hl
        ld b,(hl)
        call b5_place0
        push de
        ld a,(b5_vx)
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        pop de
        ld a,(b5_face)          ; 11 when he is left of it (its facing then), else 13
        add a,a
        ld c,a
        ld a,0Dh
        sub c
        ld c,7
        ld b,24

; --- proj_spawn ($6FB2) as msx/far23.asm x_pj_fire: A = the direction, C = the type, HL = x, DE = y, B = the speed
; (before the Difficulty): eb_fire's record (the first free one; none: none, as the arcade's 20 slots full), then its
; speed through proj_speed_by_dip ($768A: Hard + a quarter, Hardest + a half; not for type 7) x the direction's unit
b5_pj:
        push af
        push hl
        ld ix,eb_tab
        ld hl,EB_LEN
        ex de,hl
        ld a,EB_N
b5j1:
        inc (ix+0)
        dec (ix+0)
        jr z,b5j2
        add ix,de
        dec a
        jr nz,b5j1
        pop hl
        pop af
        ret
b5j2:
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
        jr z,b5j3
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
b5j3:
        ld d,0                  ; DE = the speed
        ld a,(ix+1)
        add a,a
        ld c,a
        ld b,0
        ld hl,b5_units
        add hl,bc
        ld a,(hl)
        inc hl
        push hl
        call b5_mul
        ld (ix+8),l
        ld (ix+9),h
        pop hl
        ld a,(hl)
        call b5_mul
        ld (ix+10),l
        ld (ix+11),h
        ret
b5_mul:                         ; HL = A (signed) x DE (DE kept)
        or a
        push af
        jp p,b5m1
        neg
b5m1:
        ld hl,0
        ld b,8
b5m2:
        add hl,hl
        rla
        jr nc,b5m3
        add hl,de
b5m3:
        djnz b5m2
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
b5_units:                       ; $70D2's units by direction (msx/bullets.asm eb_vel's)
        db 48,0, 45,24, 34,45, 24,59, 0,64, -19,59, -34,45, -45,24
        db -48,0, -45,-24, -34,-45, -19,-59, 0,-64, 19,-59, 34,-45, 45,-24

b5_out:                         ; HL = a world x: carry when it lies out of the camera's view (cam_x + 256, 256 px)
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

b5_place0:                      ; C = dx (facing right), B = dy: HL = x +- dx, DE = y + dy
        ld a,(b5_face)
        or a
        ld a,c
        jr z,b5p1
        neg
b5p1:
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(b5_x)
        add hl,de
        push hl
        ld a,b
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(b5_y)
        add hl,de
        ex de,hl
        pop hl
        ret

b5_shot:                        ; by body 1-8: the type-8 shot's place from the feet ($6F92 at 80 %; tools/msxboss5.py)
        db 46,-42, 46,-44, 46,-46, 46,-46, 46,-42, 46,-44, 46,-46, 46,-46
b5_lobt:                        ; by body 1-8: the type-7 lob's place from the feet ($BE06 - (40, 34) at 80 %)
        db -4,-86, -4,-89, -4,-91, -4,-91, -4,-86, -4,-89, -4,-91, -4,-91

; --- its voice (boss_voices $B9DE, each tick alive: msx/ed209.asm ed_voice's): every 16 ticks the sound at the step
; (its count / 16) of the table the ENEMY bar's full cells choose ($FFB550): 4-8 its words ($44, $42, $4E), 3 none,
; 2 to 0 its growl ($43), the more often the weaker it is
b5_voice:
        ld hl,b5_vc
        inc (hl)
        ld a,(hl)
        and 15
        ret nz
        ld a,(hl)
        rrca
        rrca
        rrca
        rrca
        and 15
        ld l,a                  ; L = the step
        ld a,(b5_bst)           ; the full cells: the first while any energy is left, the next ones while a
        ld c,a                  ; cell's worth is (B)
        ld b,0
        ld a,(b5_hp)
        or a
        jr z,b5v3
        inc b
        sub c
        jr nc,b5v1
        xor a
b5v1:
        ld d,7
b5v2:
        cp c
        jr c,b5v3
        sub c
        inc b
        dec d
        jr nz,b5v2
b5v3:
        ld a,b
        cp 4
        jr c,b5v4
        ld a,4
b5v4:
        add a,a
        add a,a
        add a,a
        add a,a
        add a,l
        ld e,a
        ld d,0
        ld hl,b5_vtab
        add hl,de
        ld a,(hl)
        or a
        ret z
        jp sfx
b5_vtab:                        ; ($BA28's tables: 0, 1, 2, 3 full cells, then 4-8; msx/ed209.asm ed_vtab's)
        db 043h,043h,043h,043h,043h,043h,043h,043h,043h,043h,043h,043h,043h,043h,043h,043h
        db 043h,0,0,043h,0,0,043h,0,0,043h,0,0,043h,0,0,0
        db 0,043h,0,0,0,0,043h,0,0,0,0,043h,0,0,0,0
        db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
        db 0,044h,0,0,042h,0,0,0,0,0,04Eh,0,0,0,0,0

; --- the boss point and the fight (F10d2; bb_call from msx/ed209.asm x_ed_tick through j_vb_tick): t02_map5 $977A,
; walk1 (docs/dossiers/F10_map5.md 2, 5). The camera at its last x (1536, tick 629) is T: every lock ($FF8FA9 0F),
; the tune's fade; T + 63 (692): the boss tune ($38: the MSX's 2), boss5_spawn, the ENEMY bar (hud_enemy_init) and
; entry 10's dark green (PAL_RAM's grades, as msx/crane.asm cr_pal). The kill (1479): the clock stopped ($FF8FB9 0),
; 4,000 points, every enemy projectile gone (proj_clear) and the death script from that tick (its first explosion
; then); it is gone after its 32nd pair (1597); 5 ticks later (1602) stage_clear_go: the silence and map 1's clear
; (msx/far2.asm x_ed_clr through clear_far2), entry 10 the map's own again.
x_b5_vt:
        ld a,(ED_PH)
        or a
        jr nz,b5v_on
        ld hl,(cam_x)           ; (phase 0) the boss point
        ld de,(st_cam_max)
        or a
        sbc hl,de
        ret c
        ld a,1
        ld (ED_PH),a
        ld a,MQ_FADE
        ld (mus_q),a
        ld hl,0
        ld (B5Q_T),hl
        jr b5v_lock
b5v_on:
        cp 3
        jr nz,b5v_lock
        ld a,0Fh                ; (the clear: the locks still)
        ld hl,cam_blk
        or (hl)
        ld (hl),a
        jp clear_far2
b5v_lock:
        ld a,0Fh                ; every lock
        ld hl,cam_blk
        or (hl)
        ld (hl),a
        ld hl,(B5Q_T)
        inc hl
        ld (B5Q_T),hl
        ld de,63
        or a
        sbc hl,de
        ret c
        jr nz,b5_fight
        ld a,2                  ; T + 63: the boss tune and boss5_spawn (its first tick T + 64)
        ld (ED_PH),a
        ld (mus_q),a
        ld hl,b5_e10            ; entry 10 the fight's 021
        call b5_pal
        ld a,B5_HP
        ld c,1
        call x_b5_init
        xor a
        ld (b5_ph),a
        ld (b5_cool),a
        ld (b5_fl),a
        ld (b5_gt),a
        inc a
        ld (b_on),a             ; (hud_enemy_init: the bar, its cell the energy >> 3)
        ld a,(b5_bst)
        ld (b_step),a
        ld a,(b5_hp)
        ld (b_hp),a
        ret
b5_fight:
        ld hl,b5_fl
        ld a,(hl)
        or a
        jr z,b5g0
        dec (hl)
b5g0:
        ld a,(b5_die)
        or a
        jr nz,b5f_die
        call x_b5_tick          ; its logic and its voice
        call b5_hits
        ld a,(b5_hp)
        or a
        ret nz
        ld (t_run),a            ; the kill: the clock stopped, proj_clear, its points, the script's first pair
        ld hl,eb_tab
        ld de,EB_LEN
        ld b,EB_N
b5f1:
        ld (hl),0
        add hl,de
        djnz b5f1
        ld de,04000h
        call score_de
        jp x_b5_tick
b5f_die:
        inc a
        jp nz,x_b5_tick         ; (its death script)
        ld hl,b5_gt             ; (gone) stage_clear_go 5 ticks after
        inc (hl)
        ld a,(hl)
        cp 5
        ret c
b5_end:                         ; the clear (msx/crane.asm cr_end's): the clock stopped, the music, the jingle's sequence
        ld a,(ED_PH)
        cp 3
        ret z
        ld hl,b5_e10+2*B5_NG    ; entry 10 the map's own again
        call b5_pal
        ld hl,eb_tab
        ld de,EB_LEN
        ld b,EB_N
b5e1:
        ld (hl),0
        add hl,de
        djnz b5e1
        ld a,3
        ld (ED_PH),a
        ld a,MQ_STOP
        ld (mus_q),a
        ld a,1
        call sfx
        xor a
        ld (b_on),a
        ld (t_run),a
        ld (clr_ev),a
        ld h,a
        ld l,a
        ld (clr_vt),hl
        ld a,(vbl_count)
        ld (clr_vl),a
        ld a,0FFh
        ld (h_e),a
        ret

b5_pal:                         ; HL -> entry 10 under each grade: into PAL_RAM's grades (the VBL writes entries 8-15
        ld de,PAL_RAM+20        ; from pal_base each frame: a one-off write to the VDP would be lost)
        ld a,B5_NG
b5pl0:
        ldi
        ldi
        ex de,hl
        ld bc,30
        add hl,bc
        ex de,hl
        dec a
        jr nz,b5pl0
        ret
B5_NG:     equ 3                ; the grades (tools/msxgrade.py GRADES: PAL_RAM's 32 bytes each)
b5_e10:                         ; entry 10 under each grade (tools/msxgrade.py grade_pal): the fight's 021, then map 5's
        db 01h,02h, 01h,03h, 01h,03h    ; own 015 (tools/m27.py PALETTES[5]; tools/msxboss5.py GREEN)
        db 05h,01h, 06h,01h, 07h,01h

        if DIFF = 0             ; (energy_by_difficulty $5E18, class 2: 20, 40, 40, 60; DIFF 0-3 Easy-Hardest)
B5_HP:     equ 20
        endif
        if DIFF = 1
B5_HP:     equ 40
        endif
        if DIFF = 2
B5_HP:     equ 40
        endif
        if DIFF = 3
B5_HP:     equ 60
        endif

; --- its hits (obj_step3-5) with ED-209's boxes at 80 % (msx/ed209.asm ed_hits, ed_touch; the $2D's own boxes are
; not read yet: I): his shots on its head and body (1 a shot, weapon 2's 4, weapon 3's 12; sound $1D), his punch on
; its body (4, sound $0B, once a punch: walk1's kill at 1479 was a punch), its touch (his loss 10, knock-back 32 px,
; its loss 1, 24 ticks apart, not while he is knocked back); a hit flashes it 2 ticks (b5_fl, for its picture)
b5_hits:
        ld hl,b5_bhd
        ld b,2
b5h1:
        push bc
        push hl
        call b5_boxb
        call b5_hshot
        jr z,b5h3
        cp 4
        jr z,b5h2
        cp 12
        jr z,b5h2
        ld a,01Dh
        call sfx
        ld a,1
b5h2:
        call b5_damage
        ld a,(b5_hp)
        or a
        jr nz,b5h3
        pop hl
        pop bc
        ret
b5h3:
        pop hl
        pop bc
        inc hl
        inc hl
        inc hl
        inc hl
        djnz b5h1
        ld a,(r_f236)           ; his punch (obj_step4)
        bit 1,a
        jr z,b5p_no
        ld a,(r_state)
        cp 2
        jr nc,b5p_no
        ld a,(r_aim)
        or a
        jr z,b5p_no
        call fist_box
        ld hl,b5_bhd+4
        call b5_boxb
        call box_hit
        jr z,b5_touch
        ld a,(b5_ph)
        or a
        jr nz,b5_touch
        inc a
        ld (b5_ph),a
        ld a,00Bh
        call sfx
        ld a,4
        call b5_damage
        ld a,(b5_hp)
        or a
        ret z
        jr b5_touch
b5p_no:
        xor a
        ld (b5_ph),a
b5_touch:
        ld a,(r_seq)
        and 3
        ret nz
        ld a,(r_state)
        cp 4
        ret z
        cp 6
        ret z
        ld a,(b5_cool)
        or a
        jr z,b5t1
        dec a
        ld (b5_cool),a
        ret
b5t1:
        call robo_body
        ld hl,b5_tch
        ld b,3
b5t2:
        push bc
        push hl
        ld c,0
        call b5_boxc
        call box_hit
        pop hl
        pop bc
        jr nz,b5t3
        inc hl
        inc hl
        inc hl
        inc hl
        djnz b5t2
        ret
b5t3:
        ld a,24
        ld (b5_cool),a
        ld a,10*DAMAGE_X
        call robo_loss
        ld hl,(b5_x)
        ld (r_kfrom),hl
        ld a,32
        ld (r_knock),a
        ld a,1
b5_damage:                      ; A = the loss: its energy less it (the bar reads b_hp), its flash 2 ticks
        ld c,a
        ld a,(b5_hp)
        or a
        ret z
        sub c
        jr nc,b5dm1
        xor a
b5dm1:
        ld (b5_hp),a
        ld (b_hp),a
        ld a,2
        ld (b5_fl),a
        ret
b5_hshot:                       ; bx_b: his shots on it (msx/crane.asm cn_shot's: weapon 2's once-through mark, slot
        ld a,(cur_slot)         ; "7"); A, flags as shot_hit
        push af
        ld a,7
        ld (cur_slot),a
        call shot_hit
        pop bc
        push af
        ld a,b
        ld (cur_slot),a
        pop af
        ret
b5_boxb:                        ; HL -> a box (dx facing right, dy, half w, h): bx_b at its x, y, its frame's bob added
        push hl
        ld a,(b5_f)
        dec a
        and 7
        ld e,a
        ld d,0
        ld hl,b5_bob
        add hl,de
        ld c,(hl)
        pop hl
b5_boxc:                        ; (C added to its dy)
        ld a,(hl)
        ld e,a
        ld a,(b5_face)
        or a
        ld a,e
        jr z,b5bb1
        neg
b5bb1:
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld hl,(b5_x)
        add hl,de
        ld (bx_b),hl
        pop hl
        inc hl
        ld a,(hl)
        add a,c
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld hl,(b5_y)
        add hl,de
        ld (bx_b+2),hl
        pop hl
        inc hl
        ld a,(hl)
        ld (bx_b+4),a
        inc hl
        ld a,(hl)
        ld (bx_b+5),a
        ret
b5_bhd:                         ; its head and body (ED-209's $D71A at 80 %: ed209_tab.inc ed_box_hd): dx, dy, half w, h
        db 2,-69,13,10
        db 6,-59,16,13
b5_bob:                         ; by body frame 1-8: the boxes' dy from frame 1's (ed209_tab.inc ed_bobs)
        db 0,-2,-5,-5,0,-2,-5,-5
b5_tch:                         ; its touch (ED-209's $D176 at 80 %: ed209_tab.inc ed_touch_boxes): dx, dy, half w, h
        db 6,-10,29,10
        db -13,-38,10,38
        db 0,-67,19,10
