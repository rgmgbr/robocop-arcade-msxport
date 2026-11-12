; msx/frame.asm (included by msx/game.asm): the frame: a tick every second VBL, its stages.

; --- the frame
wait_tick:                      ; feed the VDP until two VBLs have passed since the last tick and the
        call feed_step          ; last display update is on screen
        ld a,(ED_PH)            ; (ED-209 coming: its cells in the idle time, a line a call: msx/ed209.asm
        dec a                   ; x_ed_idle)
        jr nz,wt1
        ld a,FAR_BANK
        call mapa
        call ed_idle
wt1:
        ld a,(show_pending)
        or a
        jr nz,wait_tick
        ld a,(last_tick)
        ld b,a
        ld a,(vbl_count)
        sub b
        cp 2
        jr c,wait_tick
        ld a,(vbl_count)
        ld (last_tick),a
        ret

tick:
        ld a,(is9958)
        or a
        jr nz,tk_go
        call cam_ready38        ; V9938: while the page the camera needs is still being built, the
        jr nz,tk_held           ; game holds its tick (robocop2's cam_lock): RoboCop never runs ahead
tk_go:                          ; of the picture to be thrown back when the camera catches up
        call camera_apply
        call read_input
        ld a,(demo)             ; (the attract's demo: its inputs, msx/far2.asm)
        or a
        call nz,demo_far
        call lift_w             ; the lifts (task_1B, before his tick: msx/lift_far.asm)
        call robocop
        call feed_step          ; (the VDP fed between the tick's stages too: the V9938's page builds,
        call eb_update          ; the play-field objects' jobs, a command at a time)
        call feed_step
        call en_update          ; the spawn list and the enemy's tick (task_07, task_19)
        call fo_tick            ; the play-field objects whose picture changed (field.asm)
        call cr_tick            ; the crates (crates.asm, run from RAM)
        call edt                ; ED-209 (msx/ed209.asm, the far bank)
        call map_end            ; (a map without its boss yet: its end)
        call feed_step
        if TAGSPR
        call tag_energy
        endif
        call shots_move
        call robo_frames_comp
        call feed_step
        call robo_sprites       ; (it feeds the VDP after the budget and after his upload too)
        call an_update          ; the props' animated cell (stage 1's police car's light)
        call hud_update
        call feed_step
        call camera_decide
        jp show_set
tk_held:
        ret

cam_ready38:                    ; V9938: Z when this tick's camera step can be shown: within the page
        ld a,(st_flags)         ; (the vertical maps: both ways, msx/vscroll_far.asm)
        rrca
        jp c,camv_rdy_w
        ld a,(cam_step)         ; shown, or the next page built, or none to come (the stage's end:
        or a                    ; camera_apply waits at the edge); NZ while it is being built
        ret z
        ld e,a
        ld d,0
        ld hl,(cam_x)
        add hl,de
        ld de,(st_cam_max)
        push hl
        scf
        sbc hl,de
        pop hl
        jr c,cr1
        ex de,hl
cr1:
        ld de,(d_base)
        or a
        sbc hl,de
        ld a,l
        add a,8
        cp 16
        jr nc,cr2
        xor a
        ret
cr2:
        ld a,(b_state)
        cp 3
        ret z
        or a
        ret

; --- a map without its boss yet (st_one 0): its end, the camera at its last x and RoboCop within 40 px
; of the view's right edge, starts the stage's clear as ED-209's retreat does in map 1 (its phase 3:
; msx/far2.asm x_ed_clr, the arcade's sequence: his holster, $4A, $4C, the jingle $3B, the shutter)
map_end:
        ld a,(st_one)
        or a
        ret nz
        ld a,(ED_PH)
        or a
        ret nz
        ld hl,(cam_x)
        ld de,(st_cam_max)
        or a
        sbc hl,de
        ret c
        ld hl,(st_xend)
        ld de,-40
        add hl,de
        ex de,hl
        ld hl,(rx)
        or a
        sbc hl,de
        ret c
        ld a,3
        ld (ED_PH),a
        ld a,MQ_STOP            ; (the arcade's $C0 and $01: silence)
        ld (mus_q),a
        ld a,1
        call sfx
        xor a
        ld (t_run),a            ; (the clock stops)
        ld (clr_ev),a
        ld h,a
        ld l,a
        ld (clr_vt),hl
        ld a,(vbl_count)
        ld (clr_vl),a
        ld a,0FFh               ; (the HUD's row made again: STAGE CLEAR, msx/weapons.asm)
        ld (h_e),a
        ret
