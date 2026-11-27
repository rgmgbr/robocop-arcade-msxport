; msx/kid27e.asm (included by msx/far29.asm with M7_ON 1; F12c15, 2026-11-27): map 7's kidnapper $27's hit and death
; and the end states once he is gone (t02_map7 $98B8's sub-state 6; t02_maps' $FFB235: end_holster $9A12, end_voice
; $9A22, end7_wait $9B84, $9B9C with task_09's end7_rescue $C894 and obj_28's v28_walk $C780, $9B5C; REA). Out of FAR22
; for its room (msx/far22.asm's B800h): msx/kid27.asm's stubs call it through fx_far (FAR_AT+30, +33, +36).

x_k7h:                         ; (F12c16) RoboCop's shots on his box: obj_step3 ($4A40; REA) against hit_boxes ($D334)
        ld a,(cur_slot)         ; [$27 - 1] = $D2C6, by frame - 1: frame 4's list $D2F4 (REA read_bytes): two boxes
        push af                 ; (dx, dy, half w, half h) (8, -24, 8, 24), the body, and (24, -44, 24, 4), the arm and
        ld a,7                  ; gun held out; dx mirrored when he faces left (box_hit $7DC2: the x register's bit 31; I:
        ld (cur_slot),a         ; the arm points at RoboCop). (msx/ed25.asm e5_hshot's slot 7: weapon 2's once-through
        ld bc,8                 ; mark, $25's slot, gone by now.) Energy 1: a hit kills him; points 0 ($1F16)
        ld de,-24
        ld hl,24*256+8
        call xk7_box
        jr nz,xk7h1
        ld bc,24
        ld de,-44
        ld hl,4*256+24
        call xk7_box
xk7h1:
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

xk7_box:                       ; (F12c16) BC = dx out on his facing side, DE = dy, HL = half h x 256 + half w: shot_hit
        ld (bx_b+4),hl          ; on the box (bx_b: x, y, half w, half h; NZ a hit)
        ld hl,K7_Y
        add hl,de
        ld (bx_b+2),hl
        ld a,(k7_face)
        or a
        jr z,xkb1
        ld a,c
        cpl
        ld c,a
        ld a,b
        cpl
        ld b,a
        inc bc
xkb1:
        ld hl,(k7_x)
        add hl,bc
        ld (bx_b),hl
        jp shot_hit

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
        pop af                  ; (F12c16) v28_walk ($C780): toward him at 1.5 a tick, +$14 = rx < x (facing 1: walking
        ld de,-0180h            ; left); F12c15 had the signs the other way round (he walked away). RoboCop stands: the
        ld b,1                  ; arcade's run6 keeps him at x 835 from state 1 to 6 (V log.txt 4434-4720: end7_rescue's
        jr c,xk7r2              ; $FF8DD0 drive leaves his holster state still), so ar_joy stays 80h (no input)
        ld de,0180h
        ld b,0
xk7r2:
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
        cp 6
        jr nc,xk7e6
        ld a,6                  ; 5 ($9B5C end7_talkgo: $FFBD8E 1) -> 6 at the next tick (V MAME run6: 6 at 4720)
        ld (k7_end),a
        call xk7_vt
        ld (k7_v6),hl
        xor a
        ld (k7_s4b),a
        ret
xk7e6:                          ; (F12c16) 6 (end4_talk $9B6C: end_talk till $FFBD8E 2). talk7's box and lines ($1BCDA, a
        cp 7                    ; word a logic tick: 2 VBLs) are not drawn yet; their time is kept from the state's first
        ret z                   ; tick: line 3's sound $4B at +146 VBLs, $C0 and state 7 at +476 (V run6 4720, 4866, 5195,
        call xk7_vt             ; 5196; 146 = 2 x (1 + 21 + 19 + 32): the box, lines 1-2, FFFE's 32-tick hold)
        ld de,(k7_v6)
        or a
        sbc hl,de
        push hl
        ld de,146
        or a
        sbc hl,de
        pop hl
        ret c
        ld a,(k7_s4b)
        or a
        jr nz,xk7e6a
        inc a
        ld (k7_s4b),a
        push hl
        ld a,04Bh
        call sfx
        pop hl
xk7e6a:
        ld de,476
        or a
        sbc hl,de
        ret c
        ld a,7                  ; 7 (end_last $9AC6): $C0, the music and the effects silent (the MSX's MQ_STOP, as at a
        ld (k7_end),a           ; map's end), and the ending at once: msx/far2.asm x_flow_go sends map 7 straight to fg_next
        ld a,MQ_STOP            ; (round 10: no jingle, shutter, text nor points; V run6: only $C0 and tune $33 from 5195
        ld (mus_q),a            ; to 5273, the ending's 78 fading steps; stage_award_codes $3BF0: 00 for map 7)
        ld a,FL_CLEAR
        ld (flow),a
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

