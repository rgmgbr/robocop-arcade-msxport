; msx/scroll.asm (included by msx/game.asm): the play field: the column jobs, the V9958's ring, the
; V9938's pages, the camera.

; --- the column job: the 16 tiles of map column cj_col to (cj_x, cj_page)
col_start:                      ; A = map column; cj_x, cj_page set
        ld (cj_col),a
        ld a,CJ_ROW0
        ld (cj_row),a
        ret

feed_one:                       ; one tile of the column job, if the VDP is idle
        call vdp_busy
        rrca
        ret c
        call issue_tile
        ld hl,cj_row
        inc (hl)
        ld a,(hl)
        cp CJ_END
        ret c
        ld a,(cj_col)           ; the column done: the play-field objects on it to be drawn
        jp fo_col_done

col_now:                        ; A = map column: draw it and wait (start-up only)
        call col_start
cn1:
        call feed_one
        ld a,(cj_row)
        cp CJ_END
        jr c,cn1
        jp vdp_wait

issue_tile:
        ld a,(cj_col)
        ld l,a
        ld h,0
        add hl,hl
        ld de,MAPRAM
        add hl,de
        ld a,(cj_row)
        or a
        jr z,it2
        ld b,a
        ld de,MAP_COLS*2
it1:
        add hl,de
        djnz it1
it2:
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE = the tile
        call tc_get             ; A = its slot in the tile cache (tiles.asm)
        ld e,a
        and 15
        rlca
        rlca
        rlca
        rlca
        ld (cmd_t),a            ; SX = 16 (slot mod 16)
        ld a,e
        and 0F0h
        ld (cmd_t+2),a          ; SY = 512 + 16 (slot / 16)
        ld a,2
        ld (cmd_t+3),a
        ld a,(cj_x)
        ld (cmd_t+4),a          ; DX
        ld a,(cj_row)
        cp CJ_END-1
        ld c,16
        jr nz,it3
        ld c,CJ_LASTNY          ; (the last row: the lines above the strip only)
it3:
        rlca
        rlca
        rlca
        rlca
        ld (cmd_t+6),a          ; DY = 16 row, on page cj_page
        ld a,c
        ld (cmd_t+10),a         ; NY
        ld a,(cj_page)
        ld (cmd_t+7),a
        ld hl,cmd_t
        jp vdp_cmd_go

feed_step:                      ; the VDP's next bit of play-field work, never waiting on it: a column
        ld a,(cj_row)           ; being drawn first (the screen's edge never waits for the column it
        cp CJ_END               ; shows next), then a play-field object's job (its next command,
        jr nc,fs0               ; field.asm), then the scroll's next work
        ld a,(is9958)
        or a
        jp nz,feed_one
        ld a,(b_state)
        cp 2
        jp z,feed_one
fs0:
        ld a,(cr_jk)            ; a stack of crates' cells to redraw (a broken crate goes at once), not
        or a                    ; under the crates' explosion (msx/boom.asm: its end restores what it
        jr z,fs1                ; captured; then the cells)
        ld a,(BM_ON)            ; (or a grenade's, msx/gren.asm)
        ld hl,GN_ANY
        or (hl)
        jr nz,fs1
        call vdp_busy
        rrca
        ret c
        call cr_feed
        ret nz
fs1:
        ld a,(fo_busy)          ; a play-field object's job (its next command), or a new one
        or a
        jr nz,fs1j
        ld a,(fo_dirty)
        or a
        jr z,fs_scroll
        ld a,(is9958)           ; V9958: a column the ring lacks starts before a new job (the camera
        or a                    ; never waits for the ring: a killed gunman's hop, a job on every
        jr z,fs1j               ; tick, kept the edge's column from starting, test25's first build)
        call v58_need
        jr nz,fs_scroll
fs1j:
        call vdp_busy
        rrca
        ret c
        call fo_feed
        ret nz
        ld a,(fo_busy)          ; (none issued: the jobs done; the scroll's next work may start)
        or a
        ret nz
fs_scroll:
        call edf                ; ED-209's picture (its job, a command at a time: msx/ed209.asm)
        ret nz
        ld a,(is9958)
        or a
        jr z,fs38
        ld a,(cj_row)
        cp CJ_END
        jp c,feed_one
        jp v58_columns
fs38:
        ld a,(b_state)
        cp 1
        jr z,fs38_copy
        cp 2
        ret nz
        ld a,(cj_row)
        cp CJ_END
        jp c,feed_one
        ld a,3
        ld (b_state),a
        ret
fs38_copy:                      ; the flip that freed the other page must be on screen first
        ld a,(flip_wait)
        or a
        ret nz
        call vdp_busy
        rrca
        ret c
        jp v38_copy

cx_of:                          ; A = cam_x / 16
        ld hl,(cam_x)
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

; --- V9958: the ring
v58_start:
        ld bc,03F02h            ; R#2: page 1 (an odd page, for SP2)
        call wrreg
        ld bc,00319h            ; R#25: SP2 + MSK
        call wrreg
        xor a
        ld (col_lo),a
        ld c,0
v58s1:
        push bc
        ld a,c
        call v58_target
        ld a,c
        call col_now
        pop bc
        inc c
        ld a,c
        cp 18
        jr c,v58s1
        ld a,17
        ld (col_hi),a
        ret

v58_target:                     ; A = map column: cj_x, cj_page of its ring slot
        push af
        and 15
        rlca
        rlca
        rlca
        rlca
        ld (cj_x),a
        pop af
        rrca
        rrca
        rrca
        rrca
        and 1
        ld (cj_page),a
        ret

v58_regs:                       ; B = R#26 = (ring + 7) / 8, C = R#27 = 8 R#26 - ring (ring = cam_x mod 512)
        ld hl,(cam_x)
        ld a,h
        and 1
        ld h,a
        ld de,7
        add hl,de
        srl h
        rr l
        srl h
        rr l
        srl h
        rr l                    ; L = coarse (0-64)
        ld a,l
        and 63
        ld b,a
        ld a,l
        add a,a
        add a,a
        add a,a
        ld c,a
        ld a,(cam_x)
        ld d,a
        ld a,c
        sub d
        and 7
        ld c,a
        ret

v58_need:                       ; NZ when the ring lacks a column of [cx - 1, cx + 17] (v58_columns' range)
        call cx_of
        ld l,a
        add a,17
        cp MAP_COLS
        jr c,vnd1
        ld a,MAP_COLS-1
vnd1:
        ld b,a
        ld a,(col_hi)
        cp b
        jr c,vnd_yes
        ld a,l
        or a
        jr z,vnd2
        dec a
vnd2:
        ld b,a
        ld a,(col_lo)
        cp b
        jr z,vnd_no
        jr c,vnd_no
vnd_yes:
        or 1
        ret
vnd_no:
        xor a
        ret

v58_columns:                    ; keep [cx - 1, cx + 17] drawn, one new column at a time
        ld a,(cj_row)
        cp CJ_END
        ret c                   ; a column is still being drawn
        call cx_of
        ld l,a                  ; L = cx
        add a,17
        cp MAP_COLS
        jr c,v58c1
        ld a,MAP_COLS-1
v58c1:
        ld b,a                  ; B = the highest column wanted
        ld a,(col_hi)
        cp b
        jr nc,v58c_left
        inc a
        ld (col_hi),a
        push af
        call v58_target
        pop af
        call col_start
        ld a,(col_hi)
        sub 31
        ret c
        ld b,a
        ld a,(col_lo)
        cp b
        ret nc
        ld a,b
        ld (col_lo),a
        ret
v58c_left:
        ld a,l
        or a
        jr z,v58c2
        dec a                   ; cx - 1
v58c2:
        ld b,a                  ; B = the lowest column wanted
        ld a,(col_lo)
        cp b
        ret z
        ret c
        dec a
        ld (col_lo),a
        push af
        call v58_target
        pop af
        call col_start
        ld a,(col_lo)
        add a,31
        ld b,a
        ld a,(col_hi)
        cp b
        ret c
        ld a,b
        ld (col_hi),a
        ret

; --- V9938: two pages, R#18 and the page builds
v38_start:
        xor a
        ld (d_page),a
        ld hl,0
        ld (d_base),hl
        ld (cj_page),a
        ld c,0
v38s1:
        push bc
        ld a,c
        rlca
        rlca
        rlca
        rlca
        ld (cj_x),a
        ld a,c
        call col_now
        pop bc
        inc c
        ld a,c
        cp 16
        jr c,v38s1
        ld a,1
        ld (b_dir),a
        ld hl,16
        ld (b_base),hl
        ld a,1
        ld (b_state),a
        ret

v38_regs:                       ; B = R#2 (the shown page), C = R#18 (shift d_base - cam_x)
        ld a,(d_page)
        rrca
        rrca
        rrca                    ; page bit to bit 5
        or 01Fh
        ld b,a
        ld hl,(d_base)
        ld de,(cam_x)
        or a
        sbc hl,de               ; s = d_base - cam_x (-7..+8)
        ld a,l
        add a,7
        xor 7
        and 15
        ld c,a
        ret

v38_copy:                       ; HMMM: the shown page shifted by 16 px into the other one
        ld hl,cmd_page
        ld de,cmd_p
        ld bc,15
        ldir
        ld a,(d_page)
        ld (cmd_p+3),a          ; SY = 256 shown page
        xor 1
        ld (cmd_p+7),a          ; DY = 256 other page
        ld (cj_page),a
        ld a,(b_dir)
        dec a
        jr nz,vw_left
        ld a,16                 ; right: page x 16-255 -> 0-239, the new column at 240
        ld (cmd_p),a
        ld a,240
        ld (cj_x),a
        ld hl,(b_base)
        ld de,240
        add hl,de
        jr vw_go
vw_left:
        ld a,16                 ; left: page x 0-239 -> 16-255, the new column at 0
        ld (cmd_p+4),a
        xor a
        ld (cj_x),a
        ld hl,(b_base)
vw_go:
        ld a,l                  ; map column = HL / 16
        srl h
        rra
        srl h
        rra
        srl h
        rra
        srl h
        rra
        push af
        ld hl,cmd_p
        call vdp_cmd_go
        pop af
        call col_start
        ld a,2
        ld (b_state),a
        ret
cmd_page:                       ; HMMM 240 x PLAY_H, the play field's lines (SX, the pages, DX filled in):
        db 0,0,VIEW_Y,0, 0,0,VIEW_Y,0, 240,0, PLAY_H,0, 0, 0, 0D0h  ; never the strip under them

; --- the camera (player_camera, $18772): it keeps RoboCop's anchor within 136 px of the left edge,
; moving at most 6 px a tick; in stage 1 it never moves back.
camera_decide:
        ld a,(cam_rem)
        or a
        jr nz,cd_step
        ld hl,(rx)
        ld de,WORLD_X0+136
        or a
        sbc hl,de
        ld de,(cam_x)
        or a
        sbc hl,de               ; HL = (anchor) - 136
        jr c,cd_step
        jp m,cd_step
        ld a,h
        or a
        ld a,0FFh
        jr nz,cd_set
        ld a,l
cd_set:
        ld (cam_rem),a
cd_step:
        ld a,(cam_rem)
        cp 7
        jr c,cd_all
        ld a,6
cd_all:
        ld (cam_step),a
        ld b,a
        ld a,(cam_rem)
        sub b
        ld (cam_rem),a
        ret

camera_apply:                   ; cam_x += cam_step, within [0, CAM_MAX]
        ld a,(cam_step)
        or a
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
        jr c,ca1
        ld hl,CAM_MAX
ca1:
        ld a,(is9958)
        or a
        jr z,ca38
        ld (cam_x),hl
        ret
ca38:                           ; the shown page reaches [d_base - 8, d_base + 7]
        ld de,(d_base)
        push hl
        or a
        sbc hl,de
        ld a,l
        add a,8
        cp 16
        pop hl
        jr nc,ca38_flip
        ld (cam_x),hl
        ret
ca38_flip:
        ld a,(b_state)
        cp 3
        jr nz,ca38_wait
        ld (cam_x),hl
        ld a,1
        ld (flip_wait),a
        ld a,(d_page)
        xor 1
        ld (d_page),a
        ld hl,(b_base)
        ld (d_base),hl
        ld de,16                ; the next build, in the same direction (right in stage 1)
        add hl,de
        ld (b_base),hl
        ld a,1
        ld (b_state),a
        ld hl,(b_base)          ; no build beyond the stage
        ld de,CAM_MAX+1
        or a
        sbc hl,de
        ret c
        xor a
        ld (b_state),a
        ret
ca38_wait:                      ; not built yet: the camera waits at the page's edge
        ld hl,(d_base)
        ld de,7
        add hl,de
        ld (cam_x),hl
        ret

