; msx/ed209.asm (included by msx/far.asm, run from the far bank): ED-209, stage 1's boss (type $2C,
; obj_2c $B606). docs/ARCADE_ANALYSIS.md "ED-209", docs/ENGINE2_PLAN.md "ED-209 ... the plan".
;
; It holds no sprite slot: its logic is here, called once a tick (ed_tick), and its body and gun are
; drawn into the play field by the VDP (tools/msxed209.py's atlases, at 2/3), a command at a time
; from the feeder (ed_feed). The camera stays at the map's end from its arrival to the stage's end
; (it never goes back), so the tile cache's VRAM (page 2) holds its atlas, the background under it
; (the cache) and the scratch where a picture is composed, and the tile cache's RAM its state.
; The world keeps the arcade's places and strides; its pictures, boxes and the gun's place are 2/3
; of the arcade's about its feet. (ED_PH, the phase, is msx/equ.inc's: msx/weapons.asm's HUD reads it.)

EDR:       equ ERAM_END        ; its state that lasts (the room between ERAM_END and RAM2_AT)
ed_cnt:    equ EDR+1           ; word: the phase's ticks
ed_ld:     equ EDR+3           ; word: the atlas's bytes loaded (ED_ATLAS when done)
ed_ldf:    equ EDR+5           ; the facing of the atlas loaded or being loaded (0 right, 1 left)
ed_job:    equ EDR+6           ; its picture's job: 0 none, else the next command's step
ed_gunld:    equ EDR+7           ; 1: the gun frames are in VRAM
ED_ATLAS:  equ ED_LINES*128    ; an atlas's bytes
ED_CHUNK:  equ 1024            ; an atlas's bytes loaded a tick

EDO:       equ tc_slot         ; its object (the tile cache's RAM: unused once the camera stays put)
ex_x:      equ EDO             ; word: world x (its feet)
ex_y:      equ EDO+2           ; word: world y
ex_f:      equ EDO+4           ; its body's frame 1-8 (+$12)
ex_face:   equ EDO+5           ; 1: it faces left (+$14)
ex_act:    equ EDO+6           ; its action 0-3 (+$18)
ex_tk:     equ EDO+7           ; word: the action's ticks (+$1A)
ex_str:    equ EDO+9           ; the ticks to its next stride (+$1C)
ex_x0:     equ EDO+10          ; word: where its walk began (+$3A)
ex_gc:     equ EDO+12          ; its gun's counter (+$46)
ex_gf:     equ EDO+13          ; its gun's frame 1-3 (+$38)
ex_dir:    equ EDO+14          ; its shells' direction (+$45)
ex_hp:     equ EDO+15          ; its energy (+$17)
ex_ret:    equ EDO+16          ; 1: its retreat began (+$44 bit 0)
ex_cool:   equ EDO+17          ; ticks before its touch costs RoboCop again
ex_vx:     equ EDO+18          ; this tick's stride (-16, 0, +16)
ex_hitp:   equ EDO+19          ; 1: this punch has hit it
ex_dx:     equ EDO+20          ; word: the x drawn (0: none)
ex_df:     equ EDO+22          ; the frame, facing and gun frame drawn
ex_dface:  equ EDO+23
ex_dgf:    equ EDO+24
ex_cx:     equ EDO+25          ; word: the cache's world x (its left; its width ex_cw: 0 none)
ex_cw:     equ EDO+27
ex_ux:     equ EDO+28          ; word: the job's rectangle (the cache's and the new box's union, in
ex_uw:     equ EDO+30          ; the view)
ex_nx:     equ EDO+31          ; word: the job's x, frame, facing and gun frame
ex_nf:     equ EDO+33
ex_nface:  equ EDO+34
ex_ngf:    equ EDO+35
ex_nbx:    equ EDO+36          ; word: the job's new box (its left) and width, in the view
ex_nbw:    equ EDO+38
ex_cl:     equ EDO+39          ; ticks of the stage's clear
ed_anc:    equ EDO+40          ; word: a cell's anchor from the feet (dx, dy)
EDO_LEN:   equ 42
ED_X0:     equ 1856            ; its arrival (ed209_spawn $B99A)
ED_Y:      equ 479
ED_HP:     equ 11
ED_TOP:    equ ED_Y-256+ED_BOX0_DY ; its box's top line on a page
ED_SX:     equ ED_BOX_W        ; the scratch's x in page 2 (the cache's 0)

x_ed_tick:                      ; (the tick, after the enemies) its phase
        ld a,(ED_PH)
        or a
        jr z,et_wait
        dec a
        jr z,et_come
        dec a
        jp z,ed_fight
        dec a
        jp z,ed_clear
        ret
et_wait:                        ; the camera at the map's end: its arrival counted (task_01: the
        ld hl,(cam_x)           ; music's fade and the pause, about 64 ticks)
        ld de,CAM_MAX
        or a
        sbc hl,de
        ret c
        ld a,1
        ld (ED_PH),a
        ld hl,0
        ld (ed_cnt),hl
        ld (ed_ld),hl
        xor a
        ld (ed_job),a
        ld (ed_gunld),a
        inc a                   ; (it faces left at first: variant 1)
        ld (ed_ldf),a
        ret
et_come:                        ; (counted once the play field's work is over: no column being drawn,
        ld a,(cj_row)           ; no V9938 page being built, no crates' cells: their tiles come into
        cp CJ_END               ; page 2, the tile cache, which its atlas is about to take)
        ret c
        ld a,(cr_jk)
        or a
        ret nz
        ld a,(is9958)
        or a
        jr nz,etc0
        ld a,(b_state)
        cp 2
        ret z
etc0:
        ld hl,(ed_cnt)
        inc hl
        ld (ed_cnt),hl
        ld a,l
        cp 16                   ; (the last columns drawn first: then page 2 is its)
        call nc,ed_load
        ld a,(ed_cnt)
        cp 64
        ret c
        ld a,(ed_gunld)
        or a
        ret z                   ; (still loading)
        ld a,2                  ; ed209_spawn: x 1856, y 479, variant 1, energy 11; the ENEMY bar
        ld (ED_PH),a
        ld hl,EDO
        ld b,EDO_LEN
etc1:
        ld (hl),0
        inc hl
        djnz etc1
        ld hl,ED_X0
        ld (ex_x),hl
        ld hl,ED_Y
        ld (ex_y),hl
        ld a,1
        ld (ex_f),a
        ld (ex_face),a
        ld (ex_gf),a
        ld (b_on),a
        ld (b_step),a           ; (11 / 8: $FFB578)
        ld a,ED_HP
        ld (ex_hp),a
        ld (b_hp),a
        ld a,48                 ; its first 48 ticks
        ld (ex_tk),a
        ret

; --- its atlas: the facing ed_ldf's from the blob ED into VRAM 10000h (page 2), ED_CHUNK bytes a call;
; then the gun frames' block (both facings') at (ED_GUN_X, ED_CACHE_Y), once
ed_load:
        ld hl,(ed_ld)
        ld de,ED_ATLAS
        or a
        sbc hl,de
        jr nc,el_gun
        add hl,de               ; HL = loaded
        ld a,(ed_ldf)
        or a
        jr z,el1
        ld de,ED_PAD
        add hl,de               ; HL = the blob's offset
el1:
        ld a,h                  ; its bank at 8000h, its address there
        rlca
        rlca
        rlca
        and 7
        add a,ED_BANK
        ld (BANK_8000),a
        ld a,h
        and 1Fh
        or 80h
        ld h,a
        push hl
        ld hl,(ed_ld)           ; VRAM 10000h + loaded
        ld a,h
        rlca
        rlca
        and 3
        or 4
        di
        call vram_at
        ei
        pop hl
        ld bc,ED_CHUNK          ; the chunk: within its bank (each atlas starts on a 1 KiB step of the
        ld de,ED_ATLAS          ; blob, ED_PAD, and the banks are 8 KiB) and within the atlas
        push hl
        ld hl,(ed_ld)
        add hl,bc
        or a
        sbc hl,de
        pop hl
        jr c,el2
        jr z,el2
        push hl                 ; (the last: ED_ATLAS - loaded)
        ld hl,(ed_ld)
        ex de,hl
        or a
        sbc hl,de
        ld b,h
        ld c,l
        pop hl
el2:
        push bc
el3:
        ld a,b
        or a
        jr z,el4
        push bc
        ld b,0
        ld c,VDP_DATA
        call ed_out256
        pop bc
        dec b
        jr el3
el4:
        ld a,c
        or a
        jr z,el5
        ld b,c
        ld c,VDP_DATA
        call outi_b
el5:
        pop bc
        ld hl,(ed_ld)
        add hl,bc
        ld (ed_ld),hl
        ret
el_gun:
        ld a,(ed_gunld)
        or a
        ret nz
        ld hl,2*ED_PAD          ; the gun frames' block: ED_GUN_LINES lines of ED_GUN_W/2 bytes
        ld a,h
        rlca
        rlca
        rlca
        and 7
        add a,ED_BANK
        ld (BANK_8000),a
        inc a
        ld (ed_job),a           ; (ed_job holds the next bank meanwhile: free until its fight)
        ld a,h
        and 1Fh
        or 80h
        ld h,a
        ld de,(ED_CACHE_Y-512)*128+ED_GUN_X/2   ; VRAM 10000h + its line's
        ld b,ED_GUN_LINES
elg1:
        push bc
        push de
        push hl
        ex de,hl                ; (VRAM 10000h + DE: A16-A14 from DE's top bits)
        ld a,h
        rlca
        rlca
        and 3
        or 4
        di
        call vram_at
        ei
        pop hl
        ld b,ED_GUN_W/2
elg2:
        ld a,h                  ; (a byte past the bank's end: its next bank)
        cp 0A0h
        jr c,elg3
        ld a,(ed_job)
        ld (BANK_8000),a
        inc a
        ld (ed_job),a
        ld h,80h
elg3:
        ld a,(hl)
        out (VDP_DATA),a
        inc hl
        djnz elg2
        pop de
        ex de,hl
        ld bc,128
        add hl,bc
        ex de,hl
        pop bc
        djnz elg1
        xor a
        ld (ed_job),a
        inc a
        ld (ed_gunld),a
        ret

ed_out256:                      ; 256 bytes from HL to port C
        ld b,128
        call outi_b
        ld b,128
        jp outi_b

; --- its fight (obj_2c and its actions)
ed_fight:
        ld a,(ex_hp)            ; its energy 0 (variant 1): no more hits; its retreat once x <= camera + 192
        or a
        jr nz,zef1
        ld a,(ex_ret)
        or a
        jr nz,zef1
        ld hl,(cam_x)
        ld de,256+192
        add hl,de
        ld de,(ex_x)
        or a
        sbc hl,de
        jr c,zef1
        ld a,1
        ld (ex_ret),a
        ld a,3
        ld (ex_act),a
        xor a
        ld (ex_tk),a
        ld (ex_str),a
zef1:
        xor a
        ld (ex_vx),a
        ld a,(ex_act)
        or a
        jr nz,ef2
        ld hl,ex_tk             ; 0 ($B688): its first 48 ticks, still; then action 1
        dec (hl)
        jr nz,ef_after
        ld a,1
        ld (ex_act),a
        jr ef_after
ef2:
        dec a
        ld bc,-16*256+2         ; 1 ($B6FC): walk left, then action 2; 2 ($B888): walk right, then 1
        jr z,ef3
        dec a
        ld bc,16*256+1
        jr z,ef3
        call ed_retreat         ; 3 ($B8F6): the retreat
        ld a,(ED_PH)
        cp 2
        ret nz                  ; (gone)
        jr ef4
ef3:
        call ed_walk
ef4:
        call ed_gun_tick
ef_after:
        ld a,(ex_vx)            ; obj_after: x by its stride
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(ex_x)
        add hl,de
        ld (ex_x),hl
        call ed_hits
        call ed_touch
        ld a,(ex_hp)
        ld (b_hp),a
        jp ed_want

ed_walk:                        ; B = its stride's x, C = the other action
        ld a,(ex_tk)            ; (its first tick: where its walk began)
        or a
        jr nz,ew1
        inc a
        ld (ex_tk),a
        ld hl,(ex_x)
        ld (ex_x0),hl
ew1:
        ld hl,(ex_x)            ; |x - its start| >= $B76C[variant] (208): the other way
        ld de,(ex_x0)
        or a
        sbc hl,de
        call abs_hl
        ld de,208
        or a
        sbc hl,de
        jr c,ew2
        ld a,c
        ld (ex_act),a
        xor a
        ld (ex_tk),a
        pop hl                  ; (the arcade returns there: no gun this tick)
        jr ef_after
ew2:
        ld a,(ex_str)
        or a
        jr z,ew3
        dec a
        ld (ex_str),a
        ret
ew3:
        ld a,b
        ld (ex_vx),a
        ld a,8
        ld (ex_str),a
        jp ed_stride

ed_retreat:                     ; x past camera + 336: gone (the stage's clear); else a stride right
        ld hl,(cam_x)           ; every 4 ticks
        ld de,256+336
        add hl,de
        ld de,(ex_x)
        or a
        sbc hl,de
        jr nc,zer1
        ld a,3
        ld (ED_PH),a
        xor a
        ld (b_on),a
        ld (t_run),a            ; (the clock stops)
        ld (ex_cl),a
        ld a,0FFh               ; (the HUD's row made again: STAGE CLEAR, msx/weapons.asm)
        ld (h_e),a
        jp ed_unpaint
zer1:
        ld a,(ex_str)
        or a
        jr z,zer2
        dec a
        ld (ex_str),a
        ret
zer2:
        ld a,16
        ld (ex_vx),a
        call ed_stride
        ld a,3
        ld (ex_str),a
        ret

ed_stride:                      ; FUN_B956: its frame + 1 walking its facing's way, else - 1 (1-8 round)
        ld a,(ex_vx)
        rlca
        and 1                   ; (1: to the left)
        ld hl,ex_face
        cp (hl)
        ld hl,ex_f
        jr nz,est1
        inc (hl)
        ld a,(hl)
        cp 9
        ret c
        ld (hl),1
        ret
est1:
        dec (hl)
        ret nz
        ld (hl),8
        ret

; FUN_B772: its gun (not while it smokes): every 64 ticks it aims at RoboCop from (x, y - 80) and fires
; three shells 4 ticks apart (proj_spawn: type 5, speed 22, its aim's direction), from the gun's
; muzzle ($BE06 by frame and $BE26 by gun frame, at 2/3)
ed_gun_tick:
        ld a,(ex_hp)
        or a
        ret z
        ld a,(ex_gc)
        or a
        jr nz,eg1
        ld a,64
eg1:
        dec a
        ld (ex_gc),a
        cp 32
        jr z,eg_aim
        cp 28
        jr z,eg_fire
        cp 24
        ret nz
        jr eg_fire
eg_aim:
        ld hl,(ex_x)            ; obj_dir16 from (x, y - 80): en_dir16 on the working slot's place (free
        ld (en_x),hl            ; after the enemies' tick)
        ld hl,(ex_y)
        ld de,-80
        add hl,de
        ld (en_y),hl
        call en_dir16
        and 15
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,ed_aims
        add hl,de
        ld a,(hl)
        ld (ex_face),a
        inc hl
        ld a,(hl)
        ld (ex_dir),a
        inc hl
        ld a,(hl)
        ld (ex_gf),a
eg_fire:
        ld a,(ex_f)             ; the muzzle: x +- (gun place + its frame's muzzle) x 2/3, y + the same
        dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,ed_gun_at
        add hl,de
        ld c,(hl)               ; (dx, dy words; |dx| and |dy| < 128)
        inc hl
        inc hl
        ld b,(hl)
        ld a,(ex_gf)
        dec a
        add a,a
        ld e,a
        ld hl,ed_muzzle
        add hl,de
        ld a,(hl)
        add a,c
        ld c,a
        inc hl
        ld a,(hl)
        add a,b
        ld b,a
        ld a,(ex_face)
        or a
        ld a,c
        jr z,egf1
        neg
egf1:
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(ex_x)
        add hl,de
        ld a,(ex_vx)
        ld e,a
        rla
        sbc a,a
        ld d,a
        add hl,de
        push hl
        ld a,b
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(ex_y)
        add hl,de
        ex de,hl
        pop hl
        ld a,(ex_dir)
        ld c,5
        jp eb_fire

ed_aims:                        ; $BDC6 by direction 0-15: its facing, the shells' direction, the gun frame
        db 0,1,1,0, 0,1,1,0, 0,2,2,0, 0,3,3,0, 0,3,3,0, 1,5,3,0, 1,6,2,0, 1,7,1,0
        db 1,7,1,0, 1,7,1,0, 1,7,1,0, 1,7,1,0, 1,7,1,0, 0,1,1,0, 0,1,1,0, 0,1,1,0
ed_muzzle:                      ; $BE26 by gun frame, at 2/3: the muzzle from the gun's place (dx, dy)
        db 12,3, 6,15, -4,25

; --- its hits: his shots and his punch against its head and body ($D334 -> $D71A by frame, at 2/3:
; the head (2, -57 to -61, half 11 x 8), the body (5, -49 to -53, half 13 x 11), dx mirrored); a hit
; costs it 1 (a shot) or 4 (a punch); at 0 its points (1000), no more hits (+$27 0)
ed_hits:
        ld a,(ex_hp)
        or a
        ret z
        ld b,2
        ld hl,ed_box_hd
eh_box:
        push bc
        push hl
        call ed_box_b           ; bx_b: this box
        ld ix,shots
        ld b,NSHOTS
ehs1:
        push bc
        ld a,(ix+0)
        cp 0FFh
        jr z,ehs4
        call ed_shot_a          ; bx_a: the shot's first box
        call box_hit
        jr z,ehs4
        ld (ix+0),0FFh          ; the shot spent
        ld hl,r_nshots
        ld a,(hl)
        or a
        jr z,ehs2
        dec (hl)
ehs2:
        ld a,1
        call ed_damage
ehs4:
        ld de,SHOT_LEN
        add ix,de
        pop bc
        djnz ehs1
        call ed_punch
        pop hl
        ld de,6
        add hl,de
        pop bc
        djnz eh_box
        ret

ed_box_hd:                      ; dx, dy by frame (1-2, 3-4... as $D71A), half w, h: the head, the body
        db 2, -57, 11, 8        ; (dy for frames 1/5; 2/6 two higher, 3/4/7/8 four)
        db 0, 0
        db 5, -49, 13, 11
        db 0, 0

ed_box_b:                       ; HL -> a box: bx_b at its x, y (frames 2/6: 2 higher; 3/4/7/8: 4)
        ld a,(hl)
        ld e,a
        ld a,(ex_face)
        or a
        ld a,e
        jr z,ebb1
        neg
ebb1:
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld hl,(ex_x)
        add hl,de
        ld (bx_b),hl
        pop hl
        inc hl
        ld a,(ex_f)             ; its bob
        dec a
        and 3
        ld c,0
        jr z,ebb2
        ld c,-2
        dec a
        jr z,ebb2
        ld c,-4
ebb2:
        ld a,(hl)
        add a,c
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld hl,(ex_y)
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

ed_shot_a:                      ; IX -> his shot: bx_a its first box (shot_kind3, shot_boxes)
        ld e,a
        ld d,0
        ld hl,shot_kind3
        add hl,de
        ld a,(hl)
        add a,a
        ld e,a
        ld hl,shot_boxes
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        inc hl                  ; (its count; the first box)
        ld a,(hl)
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld l,(ix+2)
        ld h,(ix+3)
        add hl,de
        ld (bx_a),hl
        pop hl
        inc hl
        ld a,(hl)
        ld e,a
        rla
        sbc a,a
        ld d,a
        push hl
        ld l,(ix+5)
        ld h,(ix+6)
        add hl,de
        ld (bx_a+2),hl
        pop hl
        inc hl
        ld a,(hl)
        ld (bx_a+4),a
        inc hl
        ld a,(hl)
        ld (bx_a+5),a
        ret

ed_punch:                       ; his fist (19 px ahead, y - 45, crouched - 34, half 11 x 12) while
        ld a,(r_aim)            ; punching: 4, once a punch
        or a
        ret z
        ld hl,(rx)
        ld de,19
        bit 2,a
        jr z,zep1
        ld de,-19
zep1:
        add hl,de
        ld (bx_a),hl
        ld hl,(ry)
        ld de,-45
        ld a,(r_dir)
        cp 4
        jr nz,zep2
        ld de,-34
zep2:
        add hl,de
        ld (bx_a+2),hl
        ld hl,12*256+11
        ld (bx_a+4),hl
        ld a,(r_f236)
        bit 1,a
        jr z,ep_no
        ld a,(r_state)
        cp 2
        jr nc,ep_no
        call box_hit
        ret z
        ld a,(ex_hitp)
        or a
        ret nz
        inc a
        ld (ex_hitp),a
        ld a,4
        jr ed_damage
ep_no:
        xor a
        ld (ex_hitp),a
        ret

ed_damage:                      ; A = the damage: its energy less it; at 0 its points (1000)
        ld c,a
        ld a,(ex_hp)
        or a
        ret z
        sub c
        jr nc,zedm1
        xor a
zedm1:
        ld (ex_hp),a
        or a
        ret nz
        ld de,01000h
        jp score_de

; its touch ($CCD0 -> $D176, at 2/3: the feet (5, -8, 24, 8), the legs (-11, -32, 8, 32), the head (0,
; -56, 16, 8)): RoboCop loses 10 x DAMAGE_X, it loses 1; 24 ticks between touches (his knock-back,
; $596E = 32, is not ported)
ed_touch:
        ld a,(ex_cool)
        or a
        jr z,zet1
        dec a
        ld (ex_cool),a
        ret
zet1:
        ld a,(r_seq)
        and 3
        ret nz
        ld a,(r_state)
        cp 6
        ret z
        call robo_body
        ld hl,ed_touch_boxes
        ld b,3
zet2:
        push bc
        push hl
        call ed_box_b
        call box_hit
        pop hl
        pop bc
        jr nz,et3
        ld de,4
        add hl,de
        djnz zet2
        ret
et3:
        ld a,24
        ld (ex_cool),a
        ld a,10*DAMAGE_X
        call robo_loss
        ld a,1
        jr ed_damage
ed_touch_boxes:
        db 5, -8+0, 24, 8       ; (ed_box_b adds its bob: these are by frame 1's)
        db -11, -32, 8, 32
        db 0, -56, 16, 8

; --- the stage's clear: STAGE CLEAR in the HUD (msx/weapons.asm), the clock stopped; stage 2 is not
; ported: it stays there (phase 4; init again hung on the turbo R, whose game runs from its RAM)
ed_clear:
        ld hl,ex_cl
        inc (hl)
        ld a,(hl)
        cp 100
        ret c
        ld a,4
        ld (ED_PH),a
        ret

; --- its picture: the job (ed_feed, a VDP command at a time) when its x, frame, facing (its atlas's)
; or gun frame differ from those drawn
ed_want:
        ld a,(ed_job)
        or a
        ret nz                  ; (a job running)
        ld a,(ex_face)          ; its facing's atlas: loaded when it turns (it is drawn as it was
        ld hl,ed_ldf            ; meanwhile)
        cp (hl)
        jr z,ew_l1
        ld (hl),a
        ld hl,0
        ld (ed_ld),hl
ew_l1:
        ld hl,(ed_ld)
        ld de,ED_ATLAS
        or a
        sbc hl,de
        jp c,ed_load            ; (loading: no job)
        ld a,(ed_ldf)
        ld (ex_nface),a
        ld hl,(ex_x)
        ld (ex_nx),hl
        ld a,(ex_f)
        ld (ex_nf),a
        ld a,(ex_gf)
        ld (ex_ngf),a
        ld a,(ex_hp)            ; (its gun is drawn while it fights; smoking too: +$42 is never set
        ld hl,ex_dx             ; in stage 1)
        ld a,(hl)
        inc hl
        or (hl)
        jr z,ew_go              ; (none drawn yet)
        ld hl,(ex_dx)
        ld de,(ex_nx)
        or a
        sbc hl,de
        jr nz,ew_go
        ld hl,ex_df
        ld a,(ex_nf)
        cp (hl)
        jr nz,ew_go
        inc hl
        ld a,(ex_nface)
        cp (hl)
        jr nz,ew_go
        inc hl
        ld a,(ex_ngf)
        cp (hl)
        ret z
ew_go:
        ld a,(ex_cw)            ; more than a stride from the picture drawn (strides piled up while its
        or a                    ; atlas loaded): the old picture off first (job 10), then a new one (a
        jr z,ew_g1              ; union stays within a box and a stride: ED_BOX_W; none in view: a new one)
        ld hl,(ex_nx)
        ld de,(ex_dx)
        or a
        sbc hl,de
        call abs_hl
        ld de,17
        or a
        sbc hl,de
        jp nc,ed_unpaint
ew_g0:
        ld a,(ex_dface)         ; a turn and a stride together: the turn first (the box and a stride
        ld hl,ex_nface          ; only fit ED_BOX_W)
        cp (hl)
        jr z,ew_g1
        ld hl,ex_dx
        ld a,(hl)
        inc hl
        or (hl)
        jr z,ew_g1
        ld hl,(ex_dx)
        ld (ex_nx),hl
ew_g1:
        call ed_nbox            ; the new box in the view, and the union with the cache
        ld a,1
        ld (ed_job),a
        ret

ed_nbox:                        ; ex_nbx/ex_nbw: the new box clipped to the view; ex_ux/ex_uw: its union
        ld de,ED_BOX0_DX        ; with the cache's (they overlap or touch: a stride at most apart)
        ld c,ED_BOX0_W
        ld a,(ex_nface)
        or a
        jr z,enb1
        ld de,ED_BOX1_DX
        ld c,ED_BOX1_W
enb1:
        ld hl,(ex_nx)
        add hl,de
        call ed_clip            ; HL = its left, C = its width in view (0: none)
        ld (ex_nbx),hl
        ld a,c
        ld (ex_nbw),a
        ld a,(ex_cw)
        or a
        jr z,enb_new            ; (no cache: the new box alone)
        ld a,c
        or a
        jr nz,enb2
        ld hl,(ex_cx)           ; (the new box out of view: the cache's, to clear it)
        ld (ex_ux),hl
        ld a,(ex_cw)
        ld (ex_uw),a
        ret
enb_new:
        ld (ex_ux),hl
        ld a,c
        ld (ex_uw),a
        ret
enb2:
        ld de,(ex_cx)           ; left = min(nbx, cx)
        or a
        sbc hl,de
        add hl,de
        jr c,enb3
        ex de,hl
enb3:
        ld (ex_ux),hl
        ld hl,(ex_cx)           ; right = max(cx + cw, nbx + nbw)
        ld a,(ex_cw)
        call ed_add_a
        ex de,hl
        ld hl,(ex_nbx)
        ld a,(ex_nbw)
        call ed_add_a
        or a
        sbc hl,de
        add hl,de
        jr nc,enb4
        ex de,hl
enb4:
        ld de,(ex_ux)           ; width = right - left
        or a
        sbc hl,de
        ld a,l
        ld (ex_uw),a
        ret

ed_add_a:                       ; HL += A
        add a,l
        ld l,a
        ret nc
        inc h
        ret

ed_clip:                        ; HL = a world left, C = its width: clipped to the view [V, V + 256),
        ld de,(cam_x)           ; V = cam_x + 256: HL its left, C its width (0: none)
        inc d
        push hl
        or a
        sbc hl,de               ; HL = left - V
        jr nc,ecl_r0
        ld a,h                  ; left of the view by -HL
        inc a
        jr nz,ecl_none          ; (256 or more)
        ld a,l
        neg
        jr z,ecl_none
        cp c
        jr nc,ecl_none
        ld b,a
        ld a,c
        sub b
        ld c,a
        pop hl
        ex de,hl                ; HL = V
        jr ecl_r
ecl_r0:
        pop hl
ecl_r:
        push hl                 ; room = V + 256 - left
        ex de,hl
        ld hl,(cam_x)
        inc h
        inc h
        or a
        sbc hl,de
        jr c,ecl_none
        jr z,ecl_none
        ld a,h
        or a
        jr nz,ecl_ok
        ld a,l
        cp c
        jr nc,ecl_ok
        ld c,a
ecl_ok:
        pop hl
        ld b,0
        ret
ecl_none:
        pop hl
        ld bc,0
        ret

ed_unpaint:                     ; (gone) its last picture taken off: the cache back onto the page
        ld a,(ex_cw)
        or a
        ret z
        ld hl,(ex_cx)
        ld (ex_ux),hl
        ld (ex_nbx),hl
        ld (ex_uw),a
        xor a
        ld (ex_nbw),a
        ld a,10                 ; (the job's last step: the cache onto the page)
        ld (ed_job),a
        ret

; --- the job: a VDP command a call, the VDP idle (ed_feed from the feeder). Steps:
; 1 the cache's part of the union into the scratch; 2 the rest of the union from the shown page into
; the scratch; 3 the scratch into the cache (its new background); 4 its body (LMMM, TIMP) into the
; scratch; 5 its gun; 6 the scratch onto the shown page (the V9958's ring; the V9938's shown page:
; the camera never moves again, no page is built); 10 (gone) the cache onto the page.
x_ed_feed:
        ld a,(ed_job)
        dec a
        jr z,ej1
        dec a
        jp z,ej2
        dec a
        jp z,ej3
        dec a
        jp z,ej4
        dec a
        jp z,ej5
        dec a
        jp z,ej6
        dec a
        jr z,ej7
        sub 3
        jp z,ej10
ej7:                            ; (7: the last command done, the VDP idle again: the job is over; the
        xor a                   ; checks take a picture with ed_job 0 as the one drawn)
        ld (ed_job),a
        ret
ej1:                            ; the cache's part: [cx, cx + cw) to scratch x (cx - ux), when any
        ld a,2
        ld (ed_job),a
        ld a,(ex_cw)
        or a
        jr z,ej2
        ld hl,(ex_cx)
        ld de,(ex_ux)
        or a
        sbc hl,de
        ld a,l
        add a,ED_SX
        ld e,a                  ; DX
        ld a,(ex_cw)
        ld c,a                  ; NX
        xor a                   ; SX 0, SY the cache's, DY the cache's
        ld d,a
        ld hl,ED_CACHE_Y
        jp ed_hmmm_p2
ej2:                            ; the rest: the union less the cache's part, from the shown page
        ld a,3
        ld (ed_job),a
        ld a,(ex_cw)
        or a
        jr nz,ej2a
        ld hl,(ex_ux)           ; (no cache: all of the union)
        ld a,(ex_uw)
        jr ej2c
ej2a:
        ld hl,(ex_cx)           ; the strip left of the cache's, or right of it
        ld de,(ex_ux)
        or a
        sbc hl,de
        ld a,l
        or a
        jr z,ej2b
        ld hl,(ex_ux)           ; [ux, cx)
        jr ej2c
ej2b:
        ld a,(ex_uw)            ; [cx + cw, ux + uw)
        ld hl,ex_cw
        sub (hl)
        ret z                   ; (none)
        push af
        ld hl,(ex_cx)
        ld a,(ex_cw)
        ld e,a
        ld d,0
        add hl,de
        pop af
ej2c:                           ; HL = its world left, A = its width: from the shown page
        or a
        ret z
        ld c,a
        push hl
        ld de,(ex_ux)
        or a
        sbc hl,de
        ld a,l
        add a,ED_SX
        pop hl
        push af                 ; (DX in the scratch)
        push bc
        call ed_page_x          ; A = its x on the shown page, B = the page (0, 1)
        pop de
        ld c,e                  ; (NX back)
        pop de
        ld e,d                  ; E = DX
        ld d,a                  ; D = SX
        ld a,b
        jp ed_from_page
ej3:                            ; the new box's part of the scratch (its background) into the cache:
        ld hl,(ex_nbx)          ; the cache holds the box alone (a union then spans a box and a stride)
        ld (ex_cx),hl
        ld a,(ex_nbw)
        ld (ex_cw),a
        or a
        jr nz,ej3b
        ld a,6                  ; (no box in view: the union's background back onto the page)
        ld (ed_job),a
        jp ej6
ej3b:
        ld c,a
        ld a,4
        ld (ed_job),a
        ld de,(ex_ux)
        or a
        sbc hl,de
        ld a,l
        add a,ED_SX
        ld d,a                  ; SX: the scratch at nbx - ux
        ld e,0                  ; DX
        ld hl,ED_CACHE_Y
        jp ed_hmmm_p2
ej4:                            ; its body: the frame's atlas cell over the scratch (clipped to the union)
        ld a,5
        ld (ed_job),a
        ld a,(ex_nbw)
        or a
        jr z,ej4z
        ld a,(ex_nface)
        add a,a
        add a,a
        add a,a
        ld b,a
        ld a,(ex_nf)
        dec a
        add a,b
        ld l,a
        ld h,0
        add hl,hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        add hl,hl               ; x 12
        ld de,ed_tab
        add hl,de
        ld de,0                 ; (its place: the anchor)
        jp ed_lmmm_cell
ej4z:
        ld a,6
        ld (ed_job),a
        jp ej6
ej5:                            ; its gun: at the gun's place for its frame ($BE06 at 2/3, dx mirrored)
        ld a,6
        ld (ed_job),a
        ld a,(ex_nbw)
        or a
        jp z,ej6
        ld a,(ex_nf)
        dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,ed_gun_at
        add hl,de
        ld e,(hl)
        inc hl
        inc hl
        ld d,(hl)               ; E = dx, D = dy
        ld a,(ex_nface)
        or a
        ld a,e
        jr z,ej5a
        neg
ej5a:
        ld e,a
        push de
        ld a,(ex_nface)         ; its cell: per facing and gun frame
        ld b,a
        add a,a
        add a,b                 ; x 3
        ld b,a
        ld a,(ex_ngf)
        dec a
        add a,b
        ld l,a
        ld h,0
        add hl,hl
        ld e,l
        ld d,h
        add hl,hl
        add hl,de
        add hl,hl
        ld de,ed_gun
        add hl,de
        pop de
        jp ed_lmmm_cell
ej6:                            ; the scratch onto the shown page at the union
        ld a,7
        ld (ed_job),a
        ld hl,(ex_nx)           ; (drawn)
        ld (ex_dx),hl
        ld a,(ex_nf)
        ld (ex_df),a
        ld a,(ex_nface)
        ld (ex_dface),a
        ld a,(ex_ngf)
        ld (ex_dgf),a
ej6go:
        ld a,(ex_uw)
        or a
        ret z
        ld c,a
        ld hl,(ex_ux)
        call ed_page_x
        ld e,a                  ; DX
        ld d,ED_SX              ; SX
        ld a,b
        jp ed_to_page
ej10:                           ; (gone) the cache onto the page
        ld a,7
        ld (ed_job),a
        xor a
        ld (ex_cw),a
        ld a,(ex_uw)
        or a
        ret z
        ld c,a
        ld hl,(ex_ux)
        call ed_page_x
        ld e,a
        ld d,0
        ld a,b
        jp ed_to_page

ed_page_x:                      ; HL = a world x in the view: A = its x on the shown page, B = the page
        ld de,-WORLD_X0         ; (V9958: the ring, x mod 512; V9938: d_page from d_base)
        add hl,de
        ld a,(is9958)
        or a
        jr z,epx38
        ld a,h
        and 1
        ld b,a
        ld a,l
        ret
epx38:
        ld de,(d_base)
        or a
        sbc hl,de
        ld a,(d_page)
        ld b,a
        ld a,l
        ret

; the commands (cmd_p: SX, SY, DX, DY, NX, NY, CLR, ARG, CMD as R#32-R#46)
ed_hmmm_p2:                     ; HMMM in page 2: D = SX, E = DX, C = NX, HL = SY = DY (ED_BOX_H lines)
        ld (cmd_p+2),hl
        ld (cmd_p+6),hl
        ld a,d
        ld (cmd_p),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld a,e
        ld (cmd_p+4),a
        jr ed_hmmm_go
ed_from_page:                   ; HMMM from the shown page (A = 0, 1), D = SX, E = DX in the scratch, C = NX
        ld (cmd_p+3),a          ; SY high: the page
        ld a,ED_TOP
        ld (cmd_p+2),a
        ld a,d
        ld (cmd_p),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld a,e
        ld (cmd_p+4),a
        ld hl,ED_CACHE_Y
        ld (cmd_p+6),hl
        jr ed_hmmm_go
ed_to_page:                     ; HMMM to the shown page (A = 0, 1) from page 2: D = SX, E = DX, C = NX
        ld (cmd_p+7),a          ; DY high: the page
        ld a,ED_TOP
        ld (cmd_p+6),a
        ld a,d
        ld (cmd_p),a
        xor a
        ld (cmd_p+1),a
        ld (cmd_p+5),a
        ld a,e
        ld (cmd_p+4),a
        ld hl,ED_CACHE_Y
        ld (cmd_p+2),hl
ed_hmmm_go:
        ld a,c
        ld (cmd_p+8),a
        xor a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,ED_BOX_H
        ld (cmd_p+10),a
        ld a,0D0h               ; HMMM
        ld (cmd_p+14),a
        ld hl,cmd_p
        jp vdp_cmd_go

ed_lmmm_cell:                   ; HL -> a cell (x, y, w, h, dx, dy words), E = dx, D = dy of its anchor
        ld (ed_anc),de          ; from the feet: LMMM, TIMP, into the scratch at the cell's place,
        ld e,(hl)               ; clipped to the new box's part in view [nbx, nbx + nbw)
        inc hl
        ld d,(hl)
        inc hl
        ld (cmd_p),de           ; SX
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (cmd_p+2),de         ; SY
        ld a,(hl)
        ld (cmd_p+8),a          ; NX (w < 256)
        inc hl
        inc hl
        ld a,(hl)
        ld (cmd_p+10),a         ; NY
        inc hl
        inc hl
        ld a,(hl)               ; its dx from the anchor (a byte: |dx| < 128)
        inc hl
        inc hl
        ld c,(hl)               ; its dy
        ld hl,ed_anc
        add a,(hl)              ; + the anchor's dx from the feet
        ld b,a                  ; B = its left from the feet
        inc hl
        ld a,c
        add a,(hl)              ; + the anchor's dy
        sub ED_BOX0_DY          ; its line from the box's top (both facings' tops are -73)
        ld l,a
        ld h,0
        ld de,ED_CACHE_Y
        add hl,de
        ld (cmd_p+6),hl         ; DY
        ld a,b                  ; its world left: x + B
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(ex_nx)
        add hl,de
        ld de,(ex_nbx)          ; cut on the left: left < nbx
        or a
        sbc hl,de
        jr nc,elc1
        ld a,l                  ; (cut = -HL, less than the cell's width or none drawn)
        neg
        ld c,a
        ld a,(cmd_p+8)
        sub c
        ret c
        ret z
        ld (cmd_p+8),a
        ld a,(cmd_p)            ; SX + cut
        add a,c
        ld (cmd_p),a
        jr nc,elc0
        ld hl,cmd_p+1
        inc (hl)
elc0:
        ld hl,0                 ; (now at nbx)
elc1:
        add hl,de               ; HL = the left drawn (world)
        push hl
        ld de,(ex_ux)           ; DX = left - ux + ED_SX
        or a
        sbc hl,de
        ld a,l
        add a,ED_SX
        ld (cmd_p+4),a
        xor a
        ld (cmd_p+5),a
        pop hl                  ; cut on the right: left + NX > nbx + nbw
        ld a,(cmd_p+8)
        call ed_add_a
        ex de,hl                ; DE = its right
        ld hl,(ex_nbx)
        ld a,(ex_nbw)
        call ed_add_a           ; HL = the box's right
        or a
        sbc hl,de               ; HL = box's right - its right
        jr nc,elc2
        ld a,(cmd_p+8)          ; (past it by -HL)
        add a,l
        ret nc                  ; (none left)
        ret z
        ld (cmd_p+8),a
elc2:
        xor a
        ld (cmd_p+9),a
        ld (cmd_p+11),a
        ld (cmd_p+12),a
        ld (cmd_p+13),a
        ld a,098h               ; LMMM, TIMP
        ld (cmd_p+14),a
        ld hl,cmd_p
        jp vdp_cmd_go
