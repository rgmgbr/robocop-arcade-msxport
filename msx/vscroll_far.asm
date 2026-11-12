; msx/vscroll_far.asm (included by msx/far2.asm): the vertical maps' scroll (F4, docs/
; FULL_PORT_PLAN.md): the camera's vertical axis, the map rows kept drawn and the row jobs. Run from
; FAR2_BANK at A000h; what it calls maps only 8000h.
;
; The play field's pages are rings of 16 map rows (row r at page lines 16 (r mod 16)), R#23 the
; view's first map line & 255 (top = cam_y - 256 + st_viewy). dr0-dr1 are the rows every drawn
; column holds (the V9958's ring columns col_lo-col_hi; the V9938's shown page, and its other page
; once a build has copied it): at most 16, the view's rows and one more each side where the map has
; them. A column job draws dr0-dr1 (cj_first, cj_base); a row the view comes near is drawn by a row
; job, a tile a call while no column job runs, and the camera's y waits for its rows to be drawn.

; --- the camera's vertical axis (player_camera $18772): with nothing pending ($FFB268 = 0), the feet's
; anchor ay = (cam_y + 256 - y) & 511: below L (st_L, $188B2) the camera goes down by L - ay; above L'
; ($C0 in the air, L on the ground) up by ay - L'; the pending clamped to +-128 ($18896), 6 px a tick
; ($18868), the rest pending
x_cam_ydecide:
        ld a,(cam_yrem)
        or a
        jr nz,cyd_step
        ld hl,(cam_y)
        inc h                   ; + 256
        ld de,(ry)
        or a
        sbc hl,de
        ld a,h
        and 1
        jr z,cyd0
        ld a,0FFh
cyd0:
        ld h,a                  ; HL = ay, 9 bits signed (-256..255)
        ld a,(st_L)
        ld e,a
        ld d,0
        or a
        sbc hl,de               ; ay - L
        bit 7,h
        jr z,cyd_up
        ld a,h                  ; ay < L: down by L - ay (at most 127)
        inc a
        jr nz,cyd_p127
        ld a,l
        neg
        jr z,cyd_p127           ; (256)
        jp p,cyd_set
cyd_p127:
        ld a,127
        jr cyd_set
cyd_up:
        add hl,de               ; (ay, 0..255)
        ld a,(r_state)
        dec a
        ld a,0C0h               ; L': $C0 in the air (state 1), L on the ground
        jr z,cyd_u1
        ld a,(st_L)
cyd_u1:
        ld e,a
        or a
        sbc hl,de               ; ay - L'
        ld a,0
        jr c,cyd_set
        jr z,cyd_set            ; (ay <= L': none)
        ld a,l
        cp 128
        jr nc,cyd_m128
        neg                     ; up by ay - L'
        jr cyd_set
cyd_m128:
        ld a,080h               ; (-128)
cyd_set:
        ld (cam_yrem),a
cyd_step:
        ld a,(cam_yrem)
        or a
        jp m,cyd_neg
        cp 7
        jr c,cyd_s
        ld a,6
        jr cyd_s
cyd_neg:
        cp 0FAh                 ; (-6)
        jr nc,cyd_s
        ld a,0FAh
cyd_s:
        ld (cam_ystep),a
        ld b,a
        ld a,(cam_yrem)
        sub b
        ld (cam_yrem),a
        ret

; --- cam_y += cam_ystep within [256, st_cymax], held (the step pending again) while the view's rows
; there are not all drawn (dr0-dr1)
x_cam_yapply:
        ld a,(cam_ystep)
        or a
        ret z
        ld e,a
        ld d,0
        bit 7,a
        jr z,cya1
        dec d
cya1:
        ld hl,(cam_y)
        add hl,de
        ld de,256
        or a
        sbc hl,de
        add hl,de
        jr nc,cya2
        ex de,hl                ; (256 at least)
cya2:
        ld de,(st_cymax)
        or a
        sbc hl,de
        add hl,de
        jr c,cya3
        ex de,hl                ; (st_cymax at most)
cya3:
        push hl
        call cy_rows            ; B = the view's first row there, C = its last
        ld a,(dr0)
        dec a
        cp b
        jr nc,cya_held          ; (dr0 > first)
        ld a,(dr1)
        cp c
        jr c,cya_held           ; (dr1 < last)
        pop hl
        ld (cam_y),hl
        jp v_lims
cya_held:
        pop hl
        ld a,(cam_ystep)
        ld hl,cam_yrem
        add a,(hl)
        ld (hl),a
        ret

; --- the sprites' limits at the camera: v_eby = cam_y + st_viewy - 7 (the world y of the play field's
; line -15, + 264: a bullet's top line's), v_shy (his shots' lowest y: v_eby, WORLD_Y0 + 8 in maps 1
; and 5), hide_y (a hidden row's y: R#23 + 216, display line 217, never 216; HIDE_Y in maps 1 and 5)
v_lims:
        ld hl,(cam_y)
        ld a,(st_viewy)
        ld e,a
        ld d,0
        add hl,de
        ld de,-7
        add hl,de
        ld (v_eby),hl
        ld a,(st_flags)
        rrca
        jr c,vl1
        ld hl,WORLD_Y0+8
        ld (v_shy),hl
        ld a,HIDE_Y
        ld (hide_y),a
        ret
vl1:
        ld (v_shy),hl
        ld hl,(cam_y)
        ld a,(st_viewy)
        add a,l
        add a,216
        cp 216
        jr nz,vl2
        inc a
vl2:
        ld (hide_y),a
        ret

cy_rows:                        ; HL = a camera y: B = the view's first map row, C = its last
        ld de,-256
        add hl,de
        ld a,(st_viewy)
        ld e,a
        ld d,0
        add hl,de               ; top
        push hl
        call vin_row
        ld b,a
        pop hl
        ld de,PLAY_H-1
        add hl,de
        call vin_row
        ld c,a
        ret

; --- the row job (feed_step, the vertical maps, no column job running): NZ while it has work (a tile
; issued, or one to issue with the VDP busy), Z with none
x_vrows:
        ld a,(rj_on)
        or a
        jr nz,vr_go
        call vr_want
        ret z
vr_go:
        ld a,(is9958)
        or a
        jr nz,vr_t
        ld a,(rj_pass)          ; V9938: the pages flipped under it: the row again from the start
        or a
        jr nz,vr_t
        ld a,(d_page)
        ld hl,rj_page
        cp (hl)
        jr z,vr_t
        xor a
        ld (rj_on),a
        or 1
        ret
vr_t:
        call vdp_busy
        rrca
        jp c,vr_nz              ; (the VDP busy: later)
        ld a,(rj_col)           ; the tile at rj_row, rj_col
        ld (cj_col),a
        ld b,a
        ld a,(is9958)
        or a
        jr z,vr_38
        ld a,b
        call v58_target         ; (the ring's column)
        jr vr_iss
vr_38:
        ld a,(rj_base)          ; (the page's column: x 16 (col - its first))
        ld c,a
        ld a,b
        sub c
        add a,a
        add a,a
        add a,a
        add a,a
        ld (cj_x),a
        ld a,(rj_page)
        ld (cj_page),a
vr_iss:
        ld a,(rj_row)
        ld (cj_mrow),a
        call issue_tile_m
        ld hl,rj_col
        inc (hl)
        ld a,(rj_end)
        cp (hl)
        jr nz,vr_nz             ; (more columns)
        ld a,(is9958)           ; V9938: the other page too once a build has copied the shown one
        or a
        jr nz,vr_done
        ld a,(rj_pass)
        or a
        jr nz,vr_done
        ld a,(b_state)
        cp 2
        jr c,vr_done
        inc a                   ; (pass 1)
        ld (rj_pass),a
        ld a,(d_page)
        xor 1
        ld (rj_page),a
        ld hl,(b_base)
        call vr_cols
        jr vr_nz
vr_done:
        ld a,(rj_row)           ; the row drawn: dr0-dr1 take it (16 rows at most: the ring's)
        ld b,a
        ld a,(dr1)
        cp b
        jr nc,vr_up
        ld a,b                  ; (a row below)
        ld (dr1),a
        sub 15
        jr c,vr_set
        ld c,a
        ld a,(dr0)
        cp c
        jr nc,vr_set
        ld a,c
        ld (dr0),a
        jr vr_set
vr_up:
        ld a,b                  ; (a row above)
        ld (dr0),a
        add a,15
        ld c,a
        ld a,(dr1)
        cp c
        jr c,vr_set
        ld a,c
        ld (dr1),a
vr_set:
        call dr_jobs
        xor a
        ld (rj_on),a
vr_nz:
        or 1
        ret

vr_want:                        ; the next row the view wants (its rows and one each side, in the
        ld hl,(cam_y)           ; map) that dr0-dr1 lacks: NZ with the row job set up, Z with none
        call cy_rows
        ld a,b
        or a
        jr z,vrw1
        dec b                   ; (one more above)
vrw1:
        ld a,(st_rows)
        dec a
        cp c
        jr z,vrw2
        inc c                   ; (one more below)
vrw2:
        ld a,(dr1)
        cp c
        jr nc,vrw_up
        inc a                   ; the row under dr1
        jr vrw_go
vrw_up:
        ld a,(dr0)
        or a
        jr z,vrw_none            ; (row 0 drawn: none above)
        dec a
        cp b
        jr c,vrw_none            ; (the row above dr0 not wanted)
        jr vrw_go
vrw_none:
        xor a
        ret
vrw_go:
        ld (rj_row),a
        xor a
        ld (rj_pass),a
        ld a,(is9958)
        or a
        jr z,vrw_38
        call cx_of              ; V9958: the ring's columns, cut to [cx - 1, cx + 17]: all of them get it
        ld b,a
        or a
        jr z,vrw3
        dec b
vrw3:
        ld a,(col_lo)
        cp b
        jr nc,vrw4
        ld a,b
        ld (col_lo),a
vrw4:
        ld a,b
        add a,18
        ld b,a
        ld a,(col_hi)
        cp b
        jr c,vrw5
        ld a,b
        ld (col_hi),a
vrw5:
        ld a,(col_lo)
        ld (rj_col),a
        ld a,(col_hi)
        inc a
        ld (rj_end),a
        jr vrw_on
vrw_38:
        ld a,(d_page)           ; V9938: the shown page's 16 columns
        ld (rj_page),a
        ld hl,(d_base)
        call vr_cols
vrw_on:
        ld a,1
        ld (rj_on),a
        or a
        ret

vr_cols:                        ; HL = a page's base (map x): its columns as the job's, the map's only
        call vin_row            ; (/ 16)
        ld (rj_base),a
        ld (rj_col),a
        add a,16
        ld b,a
        ld a,(st_cols)
        cp b
        jr nc,vrc1
        ld b,a
vrc1:
        ld a,b
        ld (rj_end),a
        ret

dr_jobs:                        ; the column jobs draw dr0-dr1
        ld a,(dr0)
        ld c,a
        ld a,(dr1)
        sub c
        inc a
        ld b,a
        ld a,CJ_END
        sub b
        ld (cj_first),a
        ld b,a
        ld a,c
        sub b
        ld (cj_base),a
        ret
