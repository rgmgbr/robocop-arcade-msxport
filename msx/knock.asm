; msx/knock.asm (included by msx/far10.asm since F7b, msx/far5.asm's from room r1; msx/far2.asm's until then, msx/far.asm's until
; F4b-2): RoboCop knocked back, his
; state 4 (player_st4 $17E2A; docs/ARCADE_ANALYSIS.md, "Knocked back"). A touch that does not bounce
; off him ($585A[type] >= 0)
; asks for it with its distance ($596E[type]: the bike's and ED-209's 32) in $FFB3C7, signed by his
; side of the toucher (obj_step5 $57CA); here r_knock (the distance) and r_kfrom (the toucher's x), set
; by msx/bike.asm (x_bk_loss) and msx/ed209.asm (ed_touch). None while a new life's ($FFB54F).
; - player_hit_check ($18184, $FFB3C7 -> player_hit_a $18268): the next state is 4, the change pending
;   unless he is in it.
; - The state: set up ($17F06), then every tick the move ($183DE), the crates' wall ($18BB2) and the
;   frame ($1914A). Pushed away from the toucher (his x >= its x: right) at player_move's speed 9
;   (2.25 px a tick, table $18350) less a slowing that grows by 10/256 px every tick, with no control,
;   until he is the distance from where it began (32 px: 17 ticks), or an edge of the view
;   (player_clamp) or a crate ahead of his feet (put back) stops him; then state 0. His frame all along:
;   $1E, crouched $1F (his direction when it began), mirrored by his aim. His y stays: knocked in the
;   air, state 0 lets him fall (msx/crates.asm x_cr_move).

x_kb_hit:                       ; (robocop, every tick, before player_state_apply)
        ld a,(r_knock)
        or a
        ret z
        ld a,(r_invul)          ; (a new life's ticks: none, obj_step5's test of $FFB54F)
        or a
        jr nz,kbh_off
        ld a,(r_state)
        cp 6
        jr z,kbh_off            ; (dying: player_vars clears $FFB3C7 for the new life)
        ld hl,r_f236
        ld a,(hl)
        and 0C0h
        ret nz                  ; (a change already pending: the next tick)
        ld a,4
        ld (r_next),a
        ld a,(r_state)
        cp 4
        ret z
        set 6,(hl)
        ret
kbh_off:
        xor a
        ld (r_knock),a
        ret

x_kb_tick:                      ; (robocop, state 4)
        ld hl,r_f237
        bit 7,(hl)
        jr nz,kbt1
        set 7,(hl)              ; set up ($17F06): his side, the distance, where it began; no slowing yet
        ld hl,(rx)
        ld (r_kx0),hl
        ld de,(r_kfrom)
        or a
        sbc hl,de
        ld a,2                  ; (his x - its x >= 0: pushed right, direction 2; else left, 6)
        jp p,kbt0
        ld a,6
kbt0:
        ld (r_kdir),a
        ld hl,0
        ld (r_kv),hl
        ld hl,r_knock
        ld a,(hl)
        ld (r_kdist),a
        ld (hl),0
kbt1:
        ld hl,(rx)              ; the move ($183DE); his x before it, for the crates' wall
        ld (cr_prx),hl
        ld hl,(r_kv)
        ld de,10
        add hl,de
        ld (r_kv),hl
        ex de,hl
        ld hl,0240h
        or a
        sbc hl,de
        ex de,hl                ; DE = 2.25 px less the slowing (8.8)
        ld a,(r_kdir)
        cp 2
        jr z,kbt2
        xor a                   ; (left: -DE)
        sub e
        ld e,a
        sbc a,a
        sub d
        ld d,a
kbt2:
        call add_rx
        ld hl,(rx)              ; an edge of the view stops it (player_clamp)
        push hl
        call r_clamp
        pop de
        ld hl,(rx)
        or a
        sbc hl,de
        jr nz,kbt_stop
        call cr_wallj           ; a crate ahead of his feet puts him back and stops it ($18BB2)
        jr nz,kbt3
kbt_stop:
        ld hl,r_f237
        set 0,(hl)
kbt3:
        call fr_left            ; his frame ($1914A): $1E, crouched $1F, mirrored by his aim
        ld a,(r_dir)
        cp 4
        ld a,01Eh
        jr nz,kbt4
        inc a
kbt4:
        ld (r_body),a
        ld a,(r_f237)           ; stopped, or the distance from where it began: state 0
        rrca
        jr c,kbt_end
        ld hl,(rx)
        ld de,(r_kx0)
        or a
        sbc hl,de
        jr nc,kbt5
        ex de,hl
        ld hl,0
        or a
        sbc hl,de
kbt5:
        ld a,(r_kdist)
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ret c
kbt_end:
        ld hl,r_f236
        set 6,(hl)
        xor a
        ld (r_next),a
        ret
