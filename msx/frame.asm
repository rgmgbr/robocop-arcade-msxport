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
        call robocop
        call feed_step          ; (the VDP fed between the tick's stages too: the V9938's page builds,
        call eb_update          ; the play-field objects' jobs, a command at a time)
        call feed_step
        call en_update          ; the spawn list and the enemy's tick (task_07, task_19)
        call fo_tick            ; the play-field objects whose picture changed (field.asm)
        call cr_tick            ; the crates (crates.asm, run from RAM)
        call edt                ; ED-209 (msx/ed209.asm, the far bank)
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
        ld a,(cam_step)         ; shown, or the next page built, or none to come (the stage's end:
        or a                    ; camera_apply waits at the edge); NZ while it is being built
        ret z
        ld e,a
        ld d,0
        ld hl,(cam_x)
        add hl,de
        push hl
        ld de,CAM_MAX+1
        or a
        sbc hl,de
        pop hl
        jr c,cr1
        ld hl,CAM_MAX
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

