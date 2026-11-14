; msx/robocop.asm (included by msx/game.asm): RoboCop's logic (task_1a): his states, energy, death
; and new life.

; --- RoboCop (task_1a, $17B50)
; (robo_init: msx/gameinit_far.asm, in the far bank FAR2 since F1, docs/FULL_PORT_PLAN.md)

robocop:
        ld a,(r_state)          ; the stage's end (state 5): nothing touches him, no state change
        cp 5
        jp z,st_end
        call robo_hit           ; player_hit_check ($18184): a touch's knock-back asks for state 4
        ld a,(r_f236)           ; player_state_apply: a change asked last tick
        bit 6,a
        jr z,rc1
        res 6,a
        ld (r_f236),a
        ld a,(r_next)
        ld (r_state),a
        xor a
        ld (r_f237),a
rc1:
        ld a,(r_invul)          ; a new life: ticks without losses, blinking ($FFB54F)
        or a
        jr z,rc2
        dec a
        ld (r_invul),a
rc2:
        ld a,(r_hurt)           ; (a hit's flash ticks: player_put_frame counts them down)
        or a
        jr z,rc3
        dec a
        ld (r_hurt),a
rc3:
        ld hl,(rx)              ; (his place before this tick's moves: $FFB24E, $FFB250)
        ld (r_lastx),hl
        ld hl,(ry)
        ld (r_lasty),hl
        ld a,(r_state)
        or a
        jp z,st_ground
        dec a
        jp z,st_air
        cp 3
        jr z,st_knock
        cp 5
        jp z,st_dying
        ret

; state 5 (player_st5 $190EA), the stage's end: no control, no touch; he holsters his gun, the whole-
; body frames $38-$47, the step r_walk ($FFB24C) set on the arcade's time by msx/ed209.asm ed_clear
; (a frame every 8 VBLs, $47 held); his lift 0 ($18EAA). st_end_go sets it up (ed_clear, 4 VBLs
; after ED-209 has gone).
st_end:
        xor a
        ld (r_lift),a
        ld (r_hurt),a
        ld (r_flash),a
        ld a,(r_walk)
        add a,038h
        ld (r_body),a
        ret
clear_far2:                     ; (ED-209's phase 3, its far bank at A000h) the stage's clear: msx/far2.asm
        ld a,FAR2_BANK
        call mapa
        call ed_clr
        ld a,FAR_BANK
        jp mapa
st_end_go:                      ; state 5 from now; the enemies, their bullets and the spawns wait (r_seq
        ld a,5                  ; 2: as while he draws his gun; the arcade has none left by then, the
        ld (r_state),a          ; port's one-at-a-time queue may)
        xor a
        ld (r_f236),a
        ld (r_f237),a
        ld (r_walk),a
        ld (r_walk2),a
        ld a,2
        ld (r_seq),a
        ld a,8
        ld (r_dir),a
        ret

st_knock:                       ; state 4 (player_st4 $17E2A), knocked back: msx/knock.asm, in the engine
        ld hl,kb_tick           ; bank FAR5 (FAR2's until room r1, FAR's until F4b-2)
        jr kb_far
robo_hit:
        ld hl,kb_hit
kb_far:
        ld a,FAR5_BANK
        call mapa
        jp (hl)

st_dying:                       ; state 6 (player_st6 $17E80): no control; the whole-body frames $22 and
        ld a,(r_f237)           ; $23, 8 ticks each (player_frames' $19174), then a new life at his
        bit 7,a                 ; place (player_restart $3D78)
        jr nz,sd1
        or 080h
        ld (r_f237),a
        xor a
        ld (r_dphase),a
        ld (r_dtick),a
        ld (r_hurt),a
        ld a,03Eh               ; (player_st6: sound $3E)
        call sfx
sd1:
        ld a,(r_dphase)
        add a,022h
        ld (r_body),a
        ld a,(r_dtick)
        inc a
        and 7
        ld (r_dtick),a
        ret nz
        ld a,(r_dphase)
        inc a
        and 1
        ld (r_dphase),a
        ret nz
        ld hl,lives             ; the last life: the game over (msx/far2.asm), his last frame held
        if INVULN
        inc (hl)                ; (a cheat build, --invuln: a death that still comes takes no life)
        endif
        dec (hl)
        jr nz,sd_life
        ld a,FL_OVER
        ld (flow),a
        ld a,1
        ld (r_dphase),a
        ld a,023h
        ld (r_body),a
        ret
sd_life:
        ld a,030h
        call sfx
        call time_init          ; a new life: the stage's time again (player_restart $3D78), full energy,
        ld a,ENERGY             ; INVUL ticks without losses; his place, his gun and the stage as they
        ld (r_energy),a         ; were (player_vars $3A74: state 0, aim right)
        ld a,INVUL
        ld (r_invul),a
        xor a
        ld (r_state),a
        ld (r_f236),a
        ld (r_f237),a
        ld (r_hurt),a
        ld a,2
        ld (r_aim),a
        ld a,8
        ld (r_dir),a
        ret

robo_loss:                      ; A = his loss (FUN_735E): none while a new life's, nor while he dies
        ld c,a                  ; ($FF8FB9 bit 0 clear, inferred); energy less it, 0 at least; the hit's
        ld a,(r_state)          ; flash ticks
        cp 5
        ret nc                  ; (5 the stage's end, 6 dying)
        ld a,(r_invul)
        or a
        ret nz
        ld a,(r_energy)
        if INVULN
        jr rl1                  ; (a cheat build, tools/mkrom.py --invuln: no loss; the hit's flash and
        endif                   ; its knock-back as ever)
        sub c
        jr nc,rl1
        xor a
rl1:
        ld (r_energy),a
        ld a,8
        ld (r_hurt),a
        ret

; state 0, on the ground (player_st0, $17BBC)
st_ground:
        ld a,(r_f237)
        bit 7,a
        jr nz,sg1
        or 080h                 ; set up ($17EC0): no punch, no jump flag
        ld (r_f237),a
        ld a,(r_f236)
        and 0D9h
        ld (r_f236),a
        xor a
        ld (r_walk2),a
sg1:
        ld a,(r_seq)
        or a
        jp nz,sg_seq
        ld a,(st_step)          ; (maps 2-7: the tick after the round's gun draw, stage_tune's step 2: the
        or a                    ; joystick cleared once more, the map's tune; msx/far2.asm x_st_after)
        call nz,st_after_w
        ld a,(r_gun)            ; map 1's gun draw: its state 0 (t02_map1 $952A) asks it at the tick's end
        or a                    ; once the camera's x is $34F and he has no gun; he draws it in the next
        jr nz,sg2               ; tick's state 0 (player_st0 $17BBC): here, after that tick's camera_apply
        ld hl,(cam_x)           ; (the other maps draw it at the round's start: robo_init)
        ld de,GUN_CAM
        or a
        sbc hl,de
        jr c,sg2
        ld a,1
        ld (r_seq),a
        jp sg_seq
sg2:
        ld a,(st_one)
        or a
        jr nz,sg_one
        call lift_go_w          ; (on a lift: its ride, msx/lift_far.asm: Z when he rides this tick)
        jr z,sg_c
        call pg_aim_w           ; (the other maps: player_aim by the ground's class, the move with the
        call r_clamp            ; stairs' diagonals, the clamp, player_ground: msx/pground_far.asm)
        call pg_ground_w
        jr sg_c
sg_one:
        call do_aim
        call cr_move            ; (r_move, then the crates: crates.asm)
        call r_clamp
sg_c:
        call r_attack
        call fr_ground
        jp r_jumpcheck

st_after_w:                     ; (FAR2: msx/far2.asm x_st_after)
        ld a,FAR2_BANK
        call mapa
        jp st_after
pg_aim_w:                       ; (FAR5: msx/pground_far.asm, FAR2's until room r1)
        ld a,FAR5_BANK
        call mapa
        jp pg_aim
pg_ground_w:
        ld a,FAR5_BANK
        call mapa
        jp pg_ground
pg_air_w:
        ld a,FAR5_BANK
        call mapa
        jp pg_air

do_aim:                         ; player_aim ($18036)
        ld a,(joy)
        and 0Fh
        ld c,a
        ld a,(r_gun)
        or a
        jr nz,ra1
        res 0,c                 ; no gun: up is ignored
ra1:
        ld b,0
        ld hl,dir_tab
        add hl,bc
        ld a,(hl)
        ld (r_dir),a
        cp 4
        jr nz,ra2
        ld a,(r_aim)
        or a
        jr nz,ra2
        ld a,2
        ld (r_aim),a
ra2:
        ld hl,aim_tab
        add hl,bc
        ld a,(hl)
        cp 0FFh
        ret z
        ld hl,r_aim
        cp (hl)
        ret z
        ld (hl),a
        ld hl,r_f236
        res 0,(hl)              ; a turn cancels the shot
        ret
dir_tab:                        ; $180E4: the direction by joystick (ground)
        db 8, 0, 4, 8, 6, 6, 4, 8, 2, 2, 4, 8, 8, 8, 8, 8
aim_tab:                        ; $18164: the aim by joystick (FFh: keep)
        db 0FFh, 0, 0FFh, 0FFh, 6, 7, 6, 0FFh, 2, 1, 2, 0FFh, 0FFh, 0FFh, 0FFh, 0FFh

r_move:                         ; player_move ($18290): 2 px a tick right (direction 2) or left (6)
        ld a,(r_dir)
        cp 2
        ld de,0200h
        jr z,add_rx
        cp 6
        ret nz
        ld de,0FE00h
add_rx:                         ; rx += DE (signed 8.8)
        ld a,d
        rla
        sbc a,a
        ld c,a
        ld hl,rx_f
        ld a,(hl)
        add a,e
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,d
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,c
        ld (hl),a
        ret

add_ry:                         ; ry += DE (signed 8.8)
        ld a,d
        rla
        sbc a,a
        ld c,a
        ld hl,ry_f
        ld a,(hl)
        add a,e
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,d
        ld (hl),a
        inc hl
        ld a,(hl)
        adc a,c
        ld (hl),a
        ret

r_clamp:                        ; player_clamp ($18450): x within (camera + 16, camera + 240]
        ld hl,(cam_x)
        ld de,WORLD_X0+16
        add hl,de               ; the left edge (world)
        ld de,(rx)
        or a
        sbc hl,de
        jr c,rcl_right          ; edge < x
        add hl,de
        ld (rx),hl
        xor a
        ld (rx_f),a
        ret
rcl_right:
        ld hl,(cam_x)
        ld de,WORLD_X0+240
        add hl,de
        ld de,(rx)
        or a
        sbc hl,de
        ret nc                  ; x <= edge
        add hl,de
        ld (rx),hl
        xor a
        ld (rx_f),a
        ret

r_attack:                       ; player_attack ($184D6): a punch without the gun, else weapon 0
        ld a,(r_f236)
        bit 1,a
        ret nz                  ; punching
        bit 0,a
        jr nz,rat_go            ; a shot under way
        ld a,(joy_new)
        bit 4,a
        ret z
        ld a,(r_gun)
        or a
        jr z,rat_punch          ; ($FFB3C6 & $84: no gun, or an enemy within his fist)
        ld a,(close_any)
        or a
        jr nz,rat_punch
        ld a,(r_nshots)
        call w_room             ; (by weapon: 3 shots, or weapon 1's fan with none on screen)
        ret nc
        xor a
        ld (r_24a),a
        inc a
        ld (r_24b),a            ; one shot a press ($185E6), its sound ($185E7 by weapon: msx/sound.asm
        ld a,(wp_cur)           ; turns 60h + the weapon into $07, $18, $09 or $0A)
        add a,060h
        call sfx
        ld hl,r_f236
        set 0,(hl)
rat_go:
        ld a,(r_24a)
        or a
        jr nz,rat_dec
        ld a,(r_24b)
        or a
        jr nz,rat_fire
        ld hl,r_f236
        res 0,(hl)
        ret
rat_fire:
        dec a
        ld (r_24b),a
        call shot_new
        ld a,3
        ld (r_24a),a
rat_dec:
        ld hl,r_24a
        dec (hl)
        ret
rat_punch:
        ld hl,r_f236
        set 1,(hl)
        xor a
        ld (r_pphase),a
        ld (r_ptime),a
        ret

lift_go_w:                      ; (far calls into msx/lift_far.asm; NZ with no lift in the map)
        ld a,(lf_n)
        or a
        jr nz,lgw1
        inc a
        ret
lgw1:
        ld a,FAR2_BANK
        call mapa
        jp lift_go
lift_w:
        ld a,(lf_n)
        or a
        ret z
        ld a,FAR2_BANK
        call mapa
        jp lift_tick
