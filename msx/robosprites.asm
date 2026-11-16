; msx/robosprites.asm (included by msx/game.asm): RoboCop's frames and sprites.

; --- RoboCop's frames (player_frames, $18E8C)
fr_left:                        ; mirrored when the aim is 4 or more
        ld a,0FFh
        ld (r_body),a
        ld a,(r_seq)
        or a
        jr z,fl1
        ld a,(r_walk)
        add a,02Fh
        ld (r_body),a
fl1:
        ld a,(r_aim)
        cp 4
        ld a,0
        jr c,fl2
        inc a
fl2:
        ld (r_left),a
        ret

fr_ground:                      ; legs ($18FF4), lift ($19060), torso
        ld a,(r_aim)
        or a
        jr z,fg2
        ld a,(r_dir)
        cp 8
        jr z,fg2
        cp 4
        jr z,fg2
        ld hl,r_walk2
        ld a,(hl)
        inc a
        and 1
        ld (hl),a
        jr nz,fg2
        ld hl,r_walk
        ld a,(hl)
        inc a
        and 7
        ld (hl),a
fg2:
        ld a,(r_dir)
        cp 4
        jr nz,fg3
        ld a,013h               ; crouched
        ld (r_legs),a
        ld a,0F5h
        ld (r_lift),a
        jr fg4
fg3:
        ld a,(r_walk)
        ld b,a
        add a,0Ah
        ld (r_legs),a
        ld a,b
        and 2
        jr z,fg3b
        ld a,0FFh
fg3b:
        ld (r_lift),a
fg4:
        call fr_left
fr_torso:                       ; player_torso ($18EEC)
        ld a,(r_f236)
        bit 1,a
        jr z,ft_arms
        ld a,(r_pphase)         ; punching: $15 + phase, 4 ticks a phase
        add a,015h
        cp 018h
        jr nz,ft1
        ld a,016h               ; ($18 is $16's twin)
ft1:
        ld (r_torso),a
        xor a
        ld (r_flash),a
        ld (r_flh),a            ; (P7: no flash held into a punch: no punch torso has one)
        ld hl,r_ptime
        ld a,(hl)
        inc a
        ld (hl),a
        cp 4
        ret c
        ld (hl),0
        ld hl,r_pphase
        ld a,(hl)
        inc a
        and 3
        ld (hl),a
        ret nz
        ld hl,r_f236
        res 1,(hl)
        ret
ft_arms:
        xor a
        ld (r_flash),a
        ld a,(r_gun)
        or a
        ld a,048h               ; no gun
        jr z,ft2
        ld a,(r_f236)           ; firing: the flash while $FFB24A >= 2 ($18F2E)
        bit 0,a
        jr z,ft_aim
        ld a,(r_24a)
        cp 2
        jr c,ft_aim
        ld a,1
        ld (r_flash),a
        ld (r_flh),a            ; (P7: held for the picture, whichever of its ticks fired)
ft_aim:
        ld a,(r_aim)            ; the gun's torso by aim ($18FE4), never mirrored
        ld e,a
        ld d,0
        ld hl,gun_torso
        add hl,de
        ld a,(hl)
ft2:
        ld (r_torso),a
        ret
gun_torso:
        db 4, 1, 0, 0, 0, 2, 2, 3

; the composition of the frames
robo_frames_comp:
        ld a,SPR_BANK
        call map8
        ld a,(r_left)
        ld e,a
        ld d,0
        ld a,(r_body)
        cp 0FFh
        jr z,rfc_pose
        ld l,a
        ld h,0
        add hl,hl
        add hl,de
        ld de,08000h+SPR_BODY
        add hl,de
        ld a,(hl)
        cp 0FFh                 ; (not converted: keep the last)
        ret z
        ld (r_comp),a
        ret
rfc_pose:
        ld a,(r_torso)
        ld hl,torso_slots
        ld bc,9
        cpir
        ld a,8
        sub c                   ; the torso's slot
        add a,a
        ld b,a
        ld a,(r_flh)            ; (the muzzle flash in any of the picture's ticks: msx/far2.asm
        add a,b                 ; x_cad_set clears it at the burst's start)
        add a,a
        add a,e                 ; 4 slot + 2 flash + mirrored
        ld e,a
        ld a,(r_legs)
        sub 0Ah
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl               ; 64 bytes a legs frame
        add hl,de
        ld de,08000h+SPR_LOOK
        add hl,de
        ld a,(hl)
        cp 0FFh
        ret z
        ld (r_comp),a
        ret
torso_slots:                    ; tools/msxsprites.py TORSOS
        db 048h, 000h, 001h, 002h, 003h, 004h, 015h, 016h, 017h

; --- RoboCop's sprites: the composition into the back set, his attributes every tick
rec_of:                         ; A = composition: HL = its record (mapped at 8000h), B = its main
                                ; entries (n); HL -> m, then the entries (tools/msxsprites.py FORMAT)
        ld l,a
        ld h,0
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        ld a,(spr_hb)           ; (the index: stage 1's head, or maps 2-7's delta's: x_map_set; its records'
        call map8               ; banks are counted from SPR_BANK either way, tools/sprblob.py)
        ld de,08000h
        add hl,de
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        add a,SPR_BANK
        call map8
        ld hl,08000h
        add hl,de
        ld b,(hl)
        inc hl
        ret

robo_sprites:
        xor a                   ; (cf4b: one table till bud32 asks for a split)
        ld (SW_SV),a
        ld (SW_MODE),a
        ld (SW_PASS),a
        ; his attributes: y = line + dy - 1, x = anchor + dx on the sprite plane, in 16 bits. A
        ; sprite partly off the left edge (x -32..-1) takes the early clock (EC: bit 7 of its colour
        ; rows) and x + 32; one wholly off the screen goes under the display, keeping its attribute
        ; (the colour rows go with the attribute). The VDP itself cuts one at the right edge.
        ld hl,(ry)
        ld a,l
        ld (anchor_y),a         ; world y - 256: the page line (low byte)
        ld hl,(rx)
        ld de,WORLD_X0
        or a
        sbc hl,de
        ld a,(is9958)
        or a
        ld de,(cam_x)
        jr nz,rs3
        ld de,(d_base)          ; V9938: R#18 moves the sprites with the picture
rs3:
        ld (spr_base),de
        or a
        sbc hl,de
        ld (anchor16),hl
        ld a,l
        ld (anchor_x),a
rs_shots:                       ; the shots: a row each in sh_tab, centred on them, the kind in its fourth
        ld de,sh_tab            ; byte (free, or off the plane: y hide_y)
        ld ix,shots
        ld b,NSHOTS
rs_s1:
        push bc
        ld a,(ix+0)
        cp 0FFh
        jr z,rs_s8
        ld l,(ix+2)
        ld h,(ix+3)
        ld bc,WORLD_X0+8
        or a
        sbc hl,bc
        ld bc,(spr_base)
        or a
        sbc hl,bc               ; x on the sprite plane
        jr c,rs_s8
        ld a,h
        or a
        jr nz,rs_s8
        ld a,(ix+5)             ; the page line (y - 256), less 8, less 1
        sub 9
        cp 216
        jr nz,rs_s2
        dec a                   ; (a lone shot moves a line rather than end the table)
rs_s2:
        ld (de),a
        inc de
        ld a,l
        ld (de),a
        inc de
        ld a,(ix+0)
        ld c,a
        ld b,0
        ld hl,shot_kind3
        add hl,bc
        ld a,(hl)               ; the kind
        ld c,a
        add a,SHOT_SLOT
        add a,a
        add a,a
        ld (de),a
        inc de
        ld a,c
        ld (de),a
        inc de
        jr rs_s9
rs_s8:
        ld a,(hide_y)
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld (de),a
        inc de
        ld (de),a
        inc de
rs_s9:
        ld bc,SHOT_LEN
        add ix,bc
        pop bc
        djnz rs_s1
        ld a,(w2_on)            ; (maps 2-7, F5's b4c) weapon 2's shot: two sprites (msx/solids.asm x_sd_w2d)
        or a
        call nz,sdc_w2d
        ld a,(r_invul)          ; a new life blinks: not drawn in every other picture (spr_set's
        or a                    ; parity: a picture may show 1-3 ticks, P7; the arcade's MXC06 flash
        jr z,rs_hd              ; bit, every other frame)
        ld a,(spr_set)
        and 1
rs_hd:
        ld (r_hid),a
        call eb_place           ; the bullets on the sprite plane
        ld a,(mk_n)             ; the ITEM marker's rows (FAR5: msx/m1far.asm)
        or a
        jr z,rsm0
        ld a,FAR5_BANK
        call mapa
        call mk_xy5
rsm0:
        call bud_scan           ; his record and the enemies': their bands and their pairs
        ld a,32                 ; (the characters' rows first, every one of them: the budget counts their
        ld (b_room),a           ; lines from sat_buf, his first, then the enemies')
        ld de,sat_buf
        call robo_rows
        xor a
        ld (en_cut),a
        ld (en_cut+1),a
        call en_emit
        call budget             ; the projectiles' tiers, the pairs the characters' 8 or the table's 32 cut
        call feed_step
rs_room:
        ld ix,r_nb              ; the room for the enemies' rows: the table's 32 less the tag, his rows and
        call rows_sum           ; the marker's (the budget keeps within it; never more than fits)
        ld hl,mk_n
        add a,(hl)
        add a,SPR0
        neg
        add a,32
        ld (b_room),a
        ld a,(SW_SV)            ; (cf4b: a split to plan: the rows sat_buf holds)
        or a
        jr z,rs_rm
        ld a,(n_robo)
        neg
        add a,SB_ROWS
        ld (b_room),a
rs_rm:
        call en_room            ; (a dying enemy gives way when the rows cannot all be drawn: ram2.asm)
        call sw_plan_go         ; (cf4b) the split's line; NZ: none, the 32's cuts made: the room again
        jr nz,rs_room
        ld hl,(en_cut)          ; the enemies' rows again when a pair was cut, a slot gave way or they pass
        ld a,h                  ; the room
        or l
        jr nz,rs_re
        ld a,(b_room)
        ld hl,n_en
        cp (hl)
        jr c,rs_re
        ld a,(db_blk+DR_ON)
        ld hl,db_blk+DB_LEN+DR_ON
        and (hl)
        jr nz,rs_pj
        ld a,(db_blk+DR_ON)     ; (a slot gone: its rows were emitted)
        or a
        jr nz,rs_g1
        ld a,(db_blk+DR_NROWS)
        or a
        jr nz,rs_re
rs_g1:
        ld a,(db_blk+DB_LEN+DR_ON)
        or a
        jr nz,rs_pj
        ld a,(db_blk+DB_LEN+DR_NROWS)
        or a
        jr z,rs_pj
rs_re:
        call en_emit
rs_pj:
        ld a,(n_robo)           ; the shots' and bullets' rows after the characters' (tier 1's, then tier
        ld hl,n_en              ; 2's: msx/bud_far.asm x_pjr)
        add a,(hl)
        add a,a
        add a,a
        ld e,a
        ld d,sat_buf/256
        ld a,FAR4_BANK
        call mapa
        call pjr4
        ld d,SPR0               ; the places, front to back: the explosions' (list 4), tier 1's (his shots,
        ld bc,0E00h             ; the bullets), his, the other enemies' (the slot up high first), tier 2's,
        call en_pass            ; the ITEM marker's (the arcade draws the list backwards, MAP2_TRUTH 2.9:
        ld a,d                  ; the last entry on top; the user's choice, 2026-11-13: the thugs pass behind
        ld (sh_place),a         ; him; cf2: a projectile behind the characters only where its 16 lines lack
        ld hl,n_s1              ; room)
        add a,(hl)
        ld (b_place),a
        ld hl,n_b1
        add a,(hl)
        ld (r_place),a
        ld hl,n_robo
        add a,(hl)
        ld d,a
        ld bc,0
        call en_pass
        ld a,d
        ld (p2_place),a
        ld hl,n_sh
        add a,(hl)
        ld hl,n_eb
        add a,(hl)
        ld hl,n_s1
        sub (hl)
        ld hl,n_b1
        sub (hl)
        ld (mk_place),a         ; the ITEM marker's: the last rows, behind every sprite (the solids' list)
        ld a,(shk_t)            ; (a hostage killed: this picture's shake, every row's y with it, so that the
        ld hl,shk_y             ; sprites stay where they are while the scenery shakes: msx/cold_far.asm
        or (hl)                 ; x_shk_sat, F5's b2)
        ld hl,shk_sat4
        call nz,f4_jp
        call sw_prep            ; (cf4b) a split: each row's index in its tables; table A's pass first
        call rs_upload          ; his patterns and colour rows into the set being written: E = the set
        push de
        call feed_step
        pop de
rs_pass:
        push de
        ld iy,db_blk
        call en_upload          ; the enemies'
        pop de
        push de
        ld iy,db_blk+DB_LEN
        call en_upload
        pop de
        push de
        call sat_at             ; (this pass's attribute table: 1EE00h, 1EA00h; B's 1FA00h, 1FE00h)
        call vram_ati
        call sat_rows
        ld a,216                ; the table's end
        out (VDP_DATA),a
        pop de
        push de
        ld a,FAR4_BANK          ; the shots' and bullets' colour rows, at their places
        call mapa
        call pjc4
        ld a,(SW_PASS)          ; (cf2d: the projectiles left out the VDP's, msx/pvdp.asm; DE kept; once)
        or a
        call z,pv_pic4
        pop de
        ld a,(mk_n)             ; the ITEM marker's colour rows (FAR5: msx/m1far.asm)
        or a
        jr z,rs_mk
        ld a,FAR5_BANK
        call mapa
        call mk_col5
rs_mk:
        call sw_next            ; (cf4b) Z: table B's pass
        ret nz
        call rs_upload
        jr rs_pass

sat_rows:                       ; the table's rows in its order, by sat_seg (to the VDP, or a split's modes)
        ld bc,0E01h             ; the explosions' rows
        call en_pass
        ld c,VDP_DATA
        ld a,(n_robo)           ; tier 1's rows (after the characters' in sat_buf)
        ld hl,n_en
        add a,(hl)
        add a,a
        add a,a
        ld l,a
        ld h,sat_buf/256
        ld a,(n_s1)
        ld b,a
        ld a,(n_b1)
        add a,b
        call sat_seg
        push hl                 ; (tier 2's after them)
        ld hl,sat_buf           ; his
        ld a,(n_robo)
        call sat_seg
        ld bc,1                 ; the other enemies'
        call en_pass
        pop hl
        ld a,(n_s1)             ; tier 2's
        ld b,a
        ld a,(n_sh)
        sub b
        ld b,a
        ld a,(n_eb)
        add a,b
        ld b,a
        ld a,(n_b1)
        neg
        add a,b
        ld c,VDP_DATA
        call sat_seg
        ld hl,mk_rows           ; the ITEM marker's
        ld a,(mk_n)
        jp sat_seg

en_emit:                        ; the enemies' rows after his in sat_buf (n_en; the slot up high's first),
        xor a                   ; en_cut's pairs as their one-layer versions, within b_room
        ld (n_en),a
        ld a,(n_robo)
        add a,a
        add a,a
        ld e,a
        ld d,sat_buf/256
        ld iy,db_blk+DB_LEN
        call en_rows
        ld iy,db_blk
        jp en_rows

en_pass:                        ; B = 0Eh: the slots holding an explosion (list 4), 0: the others; C = 0:
        ld a,(n_robo)           ; their places (DR_PLACE = D on), 1: their rows to the VDP (sat_buf: after
        add a,a                 ; his, the slot up high's first; E its rows' offset there)
        add a,a
        ld e,a
        ld iy,db_blk+DB_LEN
        ld a,(sl_blk+SL_LEN+1)
        call enp1
        ld iy,db_blk
        ld a,(sl_blk+1)
enp1:                           ; A = the slot's type, IY -> its draw block
        cp 00Eh
        jr z,enp2
        xor a
enp2:
        cp b
        jr nz,enp9
        ld a,c
        or a
        jr nz,enp3
        ld (iy+DR_PLACE),d
        ld a,(iy+DR_NROWS)
        add a,d
        ld d,a
        jr enp9
enp3:
        push bc
        push de
        ld l,e
        ld h,sat_buf/256
        ld a,(iy+DR_NROWS)
        ld c,VDP_DATA
        call sat_seg
        pop de
        pop bc
enp9:
        ld a,(iy+DR_NROWS)
        add a,a
        add a,a
        add a,e
        ld e,a
        ret

sat_seg:                        ; HL -> rows, A = their count (0: none): to the VDP (C = VDP_DATA; B kept)
        add a,a
        add a,a
        ret z
        push bc
        ld b,a
        ld a,(SW_MODE)          ; (cf4b: a split's modes)
        or a
        jr nz,ss_sw
        call outi_b
        pop bc
        ret
ss_sw:                          ; (cf4b) 1: each row's y into SW_YL at its v (sw_prep); 2: each row at its
        push de                 ; index in this pass's table (sw_map's), hidden entries before it (DE kept)
        srl b
        srl b
        dec a
        jr nz,c4wo
c4wc:
        ld a,(SW_V)
        ld e,a
        inc a
        ld (SW_V),a
        ld a,e
        add a,SW_YL&255
        ld e,a
        ld d,SW_YL>>8
        ld a,(hl)
        ld (de),a
        inc hl
        inc hl
        inc hl
        inc hl
        djnz c4wc
        pop de
        pop bc
        ret
c4wo:
        ld a,(SW_V)
        ld e,a
        inc a
        ld (SW_V),a
        ld a,(SW_PASS)
        add a,e
        ld e,a
        ld d,SW_IA>>8
        ld a,(de)
        cp 0FFh
        jr z,c4wx
        ld e,a
c4wp:
        ld a,(SW_CUR)
        cp e
        jr nc,c4wr
        inc a
        ld (SW_CUR),a
        push bc
        push hl
        ld hl,PAD4
        ld c,VDP_DATA
        outi
        outi
        outi
        outi
        pop hl
        pop bc
        jr c4wp
c4wr:
        inc a
        ld (SW_CUR),a
        push bc
        ld c,VDP_DATA
        outi
        outi
        outi
        outi
        pop bc
        jr c4wn
c4wx:
        inc hl
        inc hl
        inc hl
        inc hl
c4wn:
        djnz c4wo
        pop de
        pop bc
        ret

; --- cf4b: the second sprite table switched at a line (msx/swfar.asm's header; docs/CHARACTERS_FIRST.md)
sw_plan_go:                     ; (after x_en_room) SW_SV 1: the line planned (FAR x_sw_plan); none found:
        ld a,(SW_SV)            ; the 32's cuts after all (FAR4 x_cut32), NZ (the room again)
        or a
        ret z
        ld a,FAR_BANK
        call mapa
        call sw_plan
        ld a,(SW_SV)
        or a
        jr z,c4s1
        xor a
        ret
c4s1:
        ld a,FAR4_BANK
        call mapa
        call cut4
        or 1
        ret

sw_prep:                        ; (before the uploads) a split planned: FAR's x_sw_prep
        ld a,(SW_SV)
        or a
        ret z
        ld a,FAR_BANK
        call mapa
        jp sw_prepf

sat_at:                         ; E = the set: HL = this pass's attribute table at its row SPR0 (1EE00h,
        ld a,SPR0               ; 1EA00h; table B's 1FA00h, 1FE00h: A13-A8 2Eh ^ 04h set 1 ^ 14h B), A = 7
        ld (SW_V),a
        ld (SW_CUR),a
        ld a,e
        add a,a
        add a,a
        xor 02Eh
        ld h,a
        ld a,(SW_PASS)
        or a
        ld a,h
        jr z,c4s9
        xor 014h
c4s9:
        ld h,a
        ld l,4*SPR0
        ld a,7
        ret

sw_next:                        ; (after a pass) Z: table B's pass next (FAR's x_sw_next); NZ: the picture
        ld a,(SW_MODE)          ; done, NX_SW its switch's R#19 (0: one table)
        cp 2
        jr nz,c4n0
        ld a,FAR_BANK
        call mapa
        jp sw_nextf
c4n0:
        xor a
        ld (NX_SW),a
        inc a
        ret

sw_grp:                         ; (a colour writer's group) A = its place: a split's pass counts its rows
        push af                 ; from there (A and the flags kept)
        ld a,(SW_MODE)
        cp 2
        jr nz,c4g9
        pop af
        ld (SW_V),a
        ret
c4g9:
        pop af
        ret

sw_row:                         ; (a colour writer's row, before its 16 bytes) a split's pass: the VRAM
        push af                 ; address of its colours in this pass's table, or SW_JUNK when it is not
        ld a,(SW_MODE)          ; there (every register kept)
        cp 2
        jr nz,c4r9
        push bc
        push hl
        ld a,(SW_V)
        ld l,a
        inc a
        ld (SW_V),a
        ld a,(SW_PASS)
        add a,l
        ld l,a
        ld h,SW_IA>>8
        ld a,(hl)
        ld hl,SW_JUNK
        inc a
        jr z,c4r1
        dec a
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,(SW_CB)
        add hl,bc
c4r1:
        ld a,7
        call vram_ati
        pop hl
        pop bc
c4r9:
        pop af
        ret
        if sat_buf & 255
        error "msx/robosprites.asm: sat_buf must start a page (the table's segments: H = sat_buf / 256)"
        endif

robo_rows:                      ; DE -> his first row: his rows (n_robo), the 216 rule; DE -> after them
        ld a,(r_hid)            ; (a new life's blink: none in every other picture, the arcade's MXC06
        or a                    ; flash bit)
        jr z,rr0
        xor a
        ld (n_robo),a
        ret
rr0:
        push de
        ld a,(r_comp)
        call rec_of             ; B = n (his record at 8000h again: the enemy's took the window)
        inc hl                  ; -> the first main entry (6 bytes each)
        push hl
        pop ix
        pop de
        xor a
        ld (last_cut),a
        ld (n_robo),a
        push de                 ; his first row, for the 216 rule
        ld iy,row_src
        call pump
        ld c,0                  ; the entry's index: its pattern slot
rs_y:                           ; (his pairs are never cut: every entry is a row of its own)
        push bc
rs_own:
        ld a,(ix+2)
        ld (iy+0),a
        ld a,(ix+3)
        ld (iy+1),a
        ld a,(ix+4)
        ld (iy+2),a
        pop bc
        push bc
        ld a,c                  ; slot i
rs_emit:
        add a,a
        add a,a
        ld (rs_pat),a           ; its pattern: slot x 4
        ld a,(anchor_y)
        add a,(ix+0)
        dec a
        ld (de),a               ; y
        ld a,(ix+1)             ; dx
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld bc,(anchor16)
        add hl,bc               ; x, 16 bits
        ld b,0                  ; its EC bit
        ld a,h
        or a
        jr z,rs_x               ; 0-255
        inc a
        jr nz,rs_hide           ; 256 on, or far left
        ld a,l
        cp 0E0h
        jr c,rs_hide            ; left of -32
        add a,32
        ld l,a
        ld b,080h               ; -32..-1: EC draws it 32 px to the left
        jr rs_x
rs_hide:
        ld a,(hide_y)
        ld (de),a
        ld l,0
rs_x:
        ld (iy+3),b
        inc de
        ld a,l
        ld (de),a               ; x
        inc de
        ld a,(rs_pat)
        ld (de),a
        inc de
        xor a
        ld (de),a
        inc de
        ld bc,4
        add iy,bc
        ld hl,n_robo
        inc (hl)
rs_skip:
        ld bc,6
        add ix,bc
        pop bc
        inc c
        dec b
        jp nz,rs_y
        pop hl                  ; no row of his may hold y 216 (it ends the table): then the whole
        ld a,(n_robo)           ; of him moves up a line
        or a
        ret z
        ld b,a
        push hl
rr1:
        ld a,(hl)
        cp 216
        jr z,rr2
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rr1
        pop hl
        ret
rr2:
        pop hl
        ld a,(n_robo)
        ld b,a
rr3:
        dec (hl)
        inc hl
        inc hl
        inc hl
        inc hl
        djnz rr3
        ret

