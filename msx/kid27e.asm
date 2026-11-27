; msx/kid27e.asm (included by msx/far29.asm with M7_ON 1; F12c15, 2026-11-27): map 7's kidnapper $27's hit and death
; and the end states once he is gone (t02_map7 $98B8's sub-state 6; t02_maps' $FFB235: end_holster $9A12, end_voice
; $9A22, end7_wait $9B84, $9B9C with task_09's end7_rescue $C894 and obj_28's v28_walk $C780, $9B5C; REA). Out of FAR22
; for its room (msx/far22.asm's B800h): msx/kid27.asm's stubs call it through fx_far (FAR_AT+30, +33, +36).

x_k7h:                         ; (F12c15) RoboCop's shots on his box (I: frame 4's body in tools/msxkid.py's picture,
        ld a,(k7_face)          ; crouched out on the president's side: its centre 24 px out on his facing side and 26 up,
        or a                    ; half 14 x 22; the arcade's box not read). Energy 1: a hit kills him; points 0 ($1F16)
        ld de,-24
        jr nz,xk7h0
        ld de,24
xk7h0:
        ld hl,(k7_x)
        add hl,de
        ld (bx_b),hl
        ld hl,K7_Y-26
        ld (bx_b+2),hl
        ld hl,22*256+14
        ld (bx_b+4),hl
        ld a,(cur_slot)         ; (msx/ed25.asm e5_hshot's: weapon 2's once-through mark, slot 7: $25's, gone by now)
        push af
        ld a,7
        ld (cur_slot),a
        call shot_hit
        pop bc
        push af
        ld a,b
        ld (cur_slot),a
        pop af
        ret z
        ld a,9                  ; dying: frame 8 for 6 ticks, 9 for 17, then gone (V MAME run6 4388, 4400, 4434); both draw
        ld (k7_act),a           ; nothing (V run6 snaps 0124, 0125: only the president is seen): his slot off (k7_slot)
        ld a,8
        ld (k7_f),a
        xor a
        ld (k7_tg),a
        ld a,23
        ld (k7_n),a
        ret

x_k7d:                          ; (F12c15) dying (his death frames 8 and 9, unseen); at the 24th tick he is gone: t02_map7's
        ld hl,k7_n              ; sub-state 6 ($98FC-$991A): $28 +$27 0, frame 1, facing 1; the clock stops ($FF8FB9 bit
        dec (hl)                ; 0: no more projectiles); $FFB235 = 1; no $C0 nor $01 (the boss tune plays on)
        ld a,(hl)
        cp 17
        jr nz,xk7d0
        ld a,9
        ld (k7_f),a
xk7d0:
        or a
        ret nz
        ld a,10
        ld (k7_act),a
        ld a,1
        ld (k8_f),a
        ld (k8_fc),a
        ld (k7_end),a
        xor a
        ld (k8_sh),a
        ld (t_run),a
        ld (clr_ev),a
        ld a,(k8_an)            ; (his held count: k8_an is +$1C + 1)
        dec a
        ld (k8_c),a
        ld a,080h               ; (task_09: the inputs cleared while the end runs; msx/lift_far.asm x_lift_tick applies ar_joy)
        ld (ar_joy),a
        ld hl,4                 ; msx/far2.asm x_ed_clr's VBLs (map 1's table: his state at 4, $4A at 84, $4C at 132) from 4:
        ld (clr_vt),hl          ; map 7's state 1 is 4 VBLs before map 1's events (V MAME run6: state 1 at 4434, $4A at
        ld a,(vbl_count)        ; 4514, $4C at 4562; map 1: the silence 2777, $4A 2861, $4C 2909)
        ld (clr_vl),a
        ret

x_k7e:                         ; (F12c15) $27 gone: map 7's end states (t02_maps $FFB235; docs/ARCADE_ANALYSIS.md "The end
        ld a,(clr_ev)           ; states"). 1 end_holster and 2 end_voice: x_ed_clr's events 0-2 (his holster, $4A, $4C),
        cp 3                    ; called from msx/ed25.asm e5v_27's end while clr_ev < 3
        ret c
        ld a,(k7_end)
        cp 4
        jr nc,xk7e4
        ld a,3                  ; 3 (end7_wait $9B84): from $4C ($FFB53A 45), 46 ticks, no jingle: x_ed_clr's VBL 224
        ld (k7_end),a           ; (132 + 92: V run6, state 4 at 4654)
        call xk7_vt
        ld de,224
        or a
        sbc hl,de
        ret c
        ld a,4
        ld (k7_end),a
        ret
xk7e4:
        jr nz,xk7e5
        ld hl,(rx)              ; 4 ($9B9C; task_09's end7_rescue $C894): within 48 px of $28, state 5 and he stops (speed 0,
        ld de,(k8_x)            ; +$47 1); else RoboCop's joystick toward him ($0800 right, $0400 left: ar_joy 88h, 84h)
        or a
        sbc hl,de
        push af
        call abs_hl
        ld de,48
        or a
        sbc hl,de
        jr nc,xk7r1
        pop af
        ld a,5
        ld (k7_end),a
        ld a,1
        ld (k8_st),a
        ld a,080h
        ld (ar_joy),a
        ret
xk7r1:
        pop af
        ld a,088h
        ld de,0180h             ; v28_walk ($C780): toward him at 1.5 a tick, facing 1 when walking left
        ld b,0
        jr c,xk7r2
        ld a,084h
        ld de,-0180h
        ld b,1
xk7r2:
        ld (ar_joy),a
        ld a,b
        ld (k8_fc),a
        ld hl,k8_xf             ; (msx/kid27.asm k7_mv's 8.8 move: his x += DE)
        ld a,(hl)
        add a,e
        ld (hl),a
        ld a,0
        adc a,a
        ld c,a
        ld a,d
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(k8_x)
        add hl,de
        ld e,c
        ld d,0
        add hl,de
        ld (k8_x),hl
        ld hl,k8_c              ; frames 1-4, the next when his count is 0 (then 4): every 5 ticks
        ld a,(hl)
        or a
        jr z,xk7r3
        dec (hl)
        ret
xk7r3:
        ld (hl),4
        ld hl,k8_f
        inc (hl)
        ld a,(hl)
        cp 5
        ret c
        ld (hl),1
        ret
xk7e5:
        ld a,6                  ; 5 ($9B5C: $FFBD8E 1) at the next tick; 6 (end4_talk $9B6C: the president's dialogue till
        ld (k7_end),a           ; $FFBD8E 2), 7 (5196: $C0) and the ending (tune $33 at 5273) are not built yet: held here
        ret

xk7_vt:                          ; HL = clr_vt: the VBLs since its start, counted on (as msx/far2.asm x_ed_clr does)
        ld a,(vbl_count)
        ld hl,clr_vl
        ld b,(hl)
        ld (hl),a
        sub b
        ld e,a
        ld d,0
        ld hl,(clr_vt)
        add hl,de
        ld (clr_vt),hl
        ret

